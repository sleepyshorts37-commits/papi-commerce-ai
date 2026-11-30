import os
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from papi_core.anchor import AnchorClient, AnchorConflict, anchor_audit_journal
from papi_core.audit import append_event, new_event, read_events
from papi_core.audit_archive import (
    AuditArchiveError,
    create_verified_archive,
    restore_verified_archive,
    verify_archive,
    inspect_archive_recovery,
)


class MemoryAnchorStore:
    """Adaptateur mémoire de test uniquement."""

    def __init__(self):
        self.head = None
        self.objects = {}

    def get_head(self):
        return self.head

    def get_checkpoint(self, checkpoint_id):
        return self.objects.get(checkpoint_id)

    def put_checkpoint(self, checkpoint_id, payload):
        existing = self.objects.get(checkpoint_id)
        if existing is not None and existing != payload:
            raise AnchorConflict("immutable checkpoint collision")
        self.objects[checkpoint_id] = payload

    def compare_and_swap_head(self, expected, replacement):
        if self.head != expected:
            return False
        self.head = replacement
        return True


class AuditArchiveTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.journal = self.root / "events.jsonl"
        self.store = MemoryAnchorStore()
        self.client = AnchorClient(self.store)
        self._append("event-1", "job.created")
        self.checkpoint = anchor_audit_journal(
            self.client, self.journal, checkpoint_id="audit-checkpoint-1"
        )
        self.archive = self.root / "archive-001"

    def tearDown(self):
        self.temporary.cleanup()

    def _append(self, event_id, action):
        append_event(
            new_event(
                event_id=event_id,
                actor="system:test",
                action=action,
                entity_type="job",
                entity_id="job-archive-test",
                details={"result": "ok"},
            ),
            self.journal,
        )

    def _create(self):
        return create_verified_archive(self.journal, self.archive, self.client)

    def test_archive_is_verified_private_and_does_not_modify_source(self):
        original = self.journal.read_bytes()
        result = self._create()

        self.assertTrue(result["verified"])
        self.assertEqual(result["event_count"], 1)
        self.assertEqual(result["checkpoint_id"], self.checkpoint["checkpoint_id"])
        self.assertEqual(self.journal.read_bytes(), original)
        self.assertEqual(set(os.listdir(self.archive)), {"manifest.json", "journal.jsonl"})
        self.assertEqual(self.archive.stat().st_mode & 0o777, 0o700)
        self.assertEqual((self.archive / "manifest.json").stat().st_mode & 0o777, 0o600)
        self.assertEqual((self.archive / "journal.jsonl").stat().st_mode & 0o777, 0o600)

    def test_archive_creation_syncs_archive_and_parent_directories(self):
        from papi_core import audit_archive

        with patch(
            "papi_core.audit_archive._fsync_directory_fd",
            wraps=audit_archive._fsync_directory_fd,
        ) as sync_directory:
            self._create()

        self.assertEqual(len(sync_directory.call_args_list), 3)
        parent_fd_before = sync_directory.call_args_list[0].args[0]
        archive_fd = sync_directory.call_args_list[1].args[0]
        parent_fd_after = sync_directory.call_args_list[2].args[0]
        self.assertIsInstance(parent_fd_before, int)
        self.assertIsInstance(archive_fd, int)
        self.assertEqual(parent_fd_before, parent_fd_after)
        self.assertNotEqual(parent_fd_before, archive_fd)

    def test_restore_syncs_pinned_parent_directory_before_success(self):
        from papi_core import audit_archive

        self._create()
        restored_path = self.root / "durable-restored.jsonl"
        with patch(
            "papi_core.audit_archive._fsync_directory_fd",
            wraps=audit_archive._fsync_directory_fd,
        ) as sync_directory:
            result = restore_verified_archive(self.archive, restored_path, self.client)

        self.assertTrue(result["restored"])
        sync_directory.assert_called_once()
        self.assertIsInstance(sync_directory.call_args.args[0], int)

    def test_restore_reports_incomplete_rollback_when_parent_sync_fails(self):
        self._create()
        restored_path = self.root / "not-durable.jsonl"
        with patch(
            "papi_core.audit_archive._fsync_directory_fd",
            side_effect=AuditArchiveError("directory fsync unavailable"),
        ):
            with self.assertRaisesRegex(AuditArchiveError, "rollback est incomplet"):
                restore_verified_archive(self.archive, restored_path, self.client)

        self.assertFalse(restored_path.exists())
        self.assertTrue(Path(f"{restored_path}.lock").exists())

    def test_restore_reports_incomplete_rollback_when_published_file_cannot_be_removed(self):
        self._create()
        restored_path = self.root / "rollback-unlink-failed.jsonl"
        from papi_core import audit_archive

        real_unlink_at = audit_archive._unlink_file_at
        rollback_unlink_attempted = False

        def fail_target_unlink(directory_fd, name):
            nonlocal rollback_unlink_attempted
            if name == restored_path.name:
                rollback_unlink_attempted = True
                raise OSError("simulated rollback unlink failure")
            return real_unlink_at(directory_fd, name)

        with (
            patch(
                "papi_core.audit_archive._fsync_directory_fd",
                side_effect=AuditArchiveError("simulated post-publication sync failure"),
            ),
            patch("papi_core.audit_archive._unlink_file_at", side_effect=fail_target_unlink),
        ):
            with self.assertRaisesRegex(AuditArchiveError, "rollback est incomplet"):
                restore_verified_archive(self.archive, restored_path, self.client)

        # The failed rollback is surfaced explicitly; the destination is left
        # for manual inspection rather than being reported as safely removed.
        self.assertTrue(rollback_unlink_attempted)
        self.assertTrue(restored_path.exists())
        self.assertTrue(Path(f"{restored_path}.lock").exists())

    def test_restore_reports_orphaned_temporary_when_cleanup_unlink_fails(self):
        self._create()
        restored_path = self.root / "temporary-cleanup-failed.jsonl"
        real_unlink = os.unlink
        temporary_names = []

        def fail_temporary_unlink(path, *args, **kwargs):
            if (
                kwargs.get("dir_fd") is not None
                and isinstance(path, str)
                and path.startswith(f".{restored_path.name}.")
                and path.endswith(".tmp")
            ):
                temporary_names.append(path)
                raise OSError("simulated temporary cleanup failure")
            return real_unlink(path, *args, **kwargs)

        with patch("papi_core.audit_archive.os.unlink", side_effect=fail_temporary_unlink):
            with self.assertRaisesRegex(
                AuditArchiveError, "temporaire n'a pas pu être supprimé"
            ):
                restore_verified_archive(self.archive, restored_path, self.client)

        self.assertEqual(len(temporary_names), 1)
        self.assertFalse(restored_path.exists())
        self.assertTrue(Path(f"{restored_path}.lock").exists())
        leftover = self.root / temporary_names[0]
        self.assertTrue(leftover.is_file())
        inspection = inspect_archive_recovery(restored_path, kind="restore-target")
        self.assertEqual(inspection["status"], "temporary_candidates_review_required")
        self.assertEqual(
            [item["name"] for item in inspection["temporary_candidates"]],
            temporary_names,
        )
        self.assertFalse(inspection["automatic_recovery"])

    def test_restore_does_not_publish_a_partial_file_after_interrupted_write(self):
        self._create()
        restored_path = self.root / "interrupted.jsonl"
        real_write = os.write
        calls = 0

        def partial_then_fail(descriptor, payload):
            nonlocal calls
            calls += 1
            if calls == 1:
                # Archive verification writes its own private temporary copy first.
                return real_write(descriptor, payload)
            if calls == 2:
                return real_write(descriptor, payload[: max(1, len(payload) // 2)])
            raise OSError("simulated interrupted write")

        with patch("papi_core.audit_archive.os.write", side_effect=partial_then_fail):
            with self.assertRaisesRegex(AuditArchiveError, "Écriture temporaire"):
                restore_verified_archive(self.archive, restored_path, self.client)

        self.assertFalse(restored_path.exists())
        self.assertTrue(Path(f"{restored_path}.lock").exists())
        self.assertEqual(Path(f"{restored_path}.lock").stat().st_mode & 0o777, 0o600)
        self.assertEqual(list(self.root.glob(f".{restored_path.name}.*.tmp")), [])

    def test_restore_does_not_publish_when_temporary_close_fails(self):
        self._create()
        restored_path = self.root / "close-failed.jsonl"
        real_open = os.open
        real_close = os.close
        target_descriptors = set()
        failed = False

        def track_open(path, flags, *args, **kwargs):
            descriptor = real_open(path, flags, *args, **kwargs)
            if (
                isinstance(path, str)
                and path.startswith(f".{restored_path.name}.")
                and path.endswith(".tmp")
            ):
                target_descriptors.add(descriptor)
            return descriptor

        def close_then_fail(descriptor):
            nonlocal failed
            real_close(descriptor)
            if descriptor in target_descriptors and not failed:
                failed = True
                raise OSError("simulated close failure")

        with (
            patch("papi_core.audit_archive.os.open", side_effect=track_open),
            patch("papi_core.audit_archive.os.close", side_effect=close_then_fail),
        ):
            with self.assertRaisesRegex(AuditArchiveError, "Fermeture"):
                restore_verified_archive(self.archive, restored_path, self.client)

        self.assertTrue(failed)
        self.assertFalse(restored_path.exists())
        self.assertTrue(Path(f"{restored_path}.lock").exists())
        self.assertEqual(list(self.root.glob(f".{restored_path.name}.*.tmp")), [])

    def test_archive_creation_removes_directory_when_temporary_close_fails(self):
        real_open = os.open
        real_close = os.close
        target_descriptors = set()
        failed = False

        def track_open(path, flags, *args, **kwargs):
            descriptor = real_open(path, flags, *args, **kwargs)
            if (
                isinstance(path, str)
                and path.startswith(".journal.jsonl.")
                and path.endswith(".tmp")
            ):
                target_descriptors.add(descriptor)
            return descriptor

        def close_then_fail(descriptor):
            nonlocal failed
            real_close(descriptor)
            if descriptor in target_descriptors and not failed:
                failed = True
                raise OSError("simulated close failure")

        with (
            patch("papi_core.audit_archive.os.open", side_effect=track_open),
            patch("papi_core.audit_archive.os.close", side_effect=close_then_fail),
        ):
            with self.assertRaisesRegex(AuditArchiveError, "Fermeture"):
                self._create()

        self.assertTrue(failed)
        self.assertFalse(self.archive.exists())
        self.assertEqual(list(self.root.glob(f".{self.archive.name}.*.tmp")), [])

    def test_archive_creation_rolls_back_when_archive_directory_sync_fails(self):
        from papi_core import audit_archive

        real_sync = audit_archive._fsync_directory_fd
        calls = 0

        def fail_archive_sync(directory_fd):
            nonlocal calls
            calls += 1
            if calls == 2:
                raise AuditArchiveError("archive directory sync unavailable")
            return real_sync(directory_fd)

        with patch(
            "papi_core.audit_archive._fsync_directory_fd",
            side_effect=fail_archive_sync,
        ):
            with self.assertRaisesRegex(AuditArchiveError, "archive directory sync unavailable"):
                self._create()

        self.assertFalse(self.archive.exists())
        self.assertGreaterEqual(calls, 3)

    def test_archive_creation_fails_closed_without_dir_fd_support(self):
        with patch("papi_core.audit_archive.SUPPORTS_OPEN_DIR_FD", False):
            with self.assertRaisesRegex(AuditArchiveError, "par descripteur"):
                self._create()
        self.assertFalse(self.archive.exists())

    def test_archive_creation_pins_destination_parent_before_ancestor_is_replaced(self):
        base = self.root / "base"
        alias = base / "alias"
        parent = alias / "parent"
        parent.mkdir(parents=True)
        attacker_parent = self.root / "attacker" / "parent"
        attacker_parent.mkdir(parents=True)
        moved_alias = base / "alias-original"
        original_open = os.open
        swapped = False

        symlink_probe = self.root / "symlink-probe"
        try:
            os.symlink(self.root, symlink_probe)
        except (OSError, NotImplementedError) as exc:
            self.skipTest(f"Liens symboliques indisponibles : {exc}")
        else:
            symlink_probe.unlink()

        def replace_ancestor_before_descending(path, flags, *args, **kwargs):
            nonlocal swapped
            if (
                not swapped
                and path == "parent"
                and kwargs.get("dir_fd") is not None
            ):
                os.rename(alias, moved_alias)
                os.symlink(self.root / "attacker", alias)
                swapped = True
            return original_open(path, flags, *args, **kwargs)

        archive_path = parent / "archive"
        with patch(
            "papi_core.audit_archive.os.open",
            side_effect=replace_ancestor_before_descending,
        ):
            result = create_verified_archive(self.journal, archive_path, self.client)

        pinned_archive = moved_alias / "parent" / "archive"
        self.assertTrue(swapped)
        self.assertTrue(result["verified"])
        self.assertTrue(pinned_archive.is_dir())
        self.assertFalse((attacker_parent / "archive").exists())
        self.assertTrue(verify_archive(pinned_archive, self.client)["verified"])

    def test_archive_creation_pins_source_parent_before_ancestor_is_replaced(self):
        base = self.root / "source-base"
        alias = base / "alias"
        parent = alias / "parent"
        parent.mkdir(parents=True)
        source = parent / "events.jsonl"
        append_event(
            new_event(
                event_id="source-pinned-event",
                actor="system:test",
                action="job.created",
                entity_type="job",
                entity_id="source-pinned-job",
                details={"result": "original"},
            ),
            source,
        )
        source_client = AnchorClient(MemoryAnchorStore())
        anchor_audit_journal(
            source_client, source, checkpoint_id="source-pinned-checkpoint"
        )
        original_raw = source.read_bytes()

        attacker_parent = self.root / "source-attacker" / "parent"
        attacker_parent.mkdir(parents=True)
        attacker_source = attacker_parent / "events.jsonl"
        append_event(
            new_event(
                event_id="attacker-event",
                actor="system:test",
                action="job.created",
                entity_type="job",
                entity_id="attacker-job",
                details={"result": "attacker"},
            ),
            attacker_source,
        )

        moved_alias = base / "alias-original"
        original_open = os.open
        swapped = False

        symlink_probe = self.root / "source-symlink-probe"
        try:
            os.symlink(self.root, symlink_probe)
        except (OSError, NotImplementedError) as exc:
            self.skipTest(f"Liens symboliques indisponibles : {exc}")
        else:
            symlink_probe.unlink()

        def replace_ancestor_before_descending(path, flags, *args, **kwargs):
            nonlocal swapped
            if (
                not swapped
                and path == "parent"
                and kwargs.get("dir_fd") is not None
            ):
                os.rename(alias, moved_alias)
                os.symlink(self.root / "source-attacker", alias)
                swapped = True
            return original_open(path, flags, *args, **kwargs)

        destination = self.root / "source-pinned-archive"
        with patch(
            "papi_core.audit_archive.os.open",
            side_effect=replace_ancestor_before_descending,
        ):
            result = create_verified_archive(source, destination, source_client)

        self.assertTrue(swapped)
        self.assertTrue(result["verified"])
        self.assertEqual((destination / "journal.jsonl").read_bytes(), original_raw)
        self.assertEqual((moved_alias / "parent" / "events.jsonl").read_bytes(), original_raw)
        self.assertNotEqual(attacker_source.read_bytes(), original_raw)

    def test_archive_requires_a_checkpoint_matching_the_current_journal(self):
        self._append("event-2", "job.updated")
        with self.assertRaises(AuditArchiveError):
            self._create()
        self.assertFalse(self.archive.exists())

    def test_archive_requires_an_existing_verified_anchor(self):
        unanchored = AnchorClient(MemoryAnchorStore())
        with self.assertRaises(AuditArchiveError):
            create_verified_archive(self.journal, self.archive, unanchored)
        self.assertFalse(self.archive.exists())

    def test_archive_refuses_to_overwrite_an_existing_directory(self):
        self._create()
        before = (self.archive / "journal.jsonl").read_bytes()
        with self.assertRaises(AuditArchiveError):
            self._create()
        self.assertEqual((self.archive / "journal.jsonl").read_bytes(), before)

    def test_verification_rejects_modified_journal_bytes(self):
        self._create()
        path = self.archive / "journal.jsonl"
        path.write_bytes(path.read_bytes() + b" ")
        with self.assertRaises(AuditArchiveError):
            verify_archive(self.archive, self.client)

    def test_verification_pins_parent_before_ancestor_is_replaced(self):
        base = self.root / "base"
        alias = base / "alias"
        parent = alias / "parent"
        archive = parent / "archive"
        parent.mkdir(parents=True)
        create_verified_archive(self.journal, archive, self.client)

        attacker_archive = self.root / "attacker" / "parent" / "archive"
        attacker_archive.mkdir(parents=True, mode=0o700)
        attacker_archive.chmod(0o700)
        moved_alias = base / "alias-original"
        original_open = os.open
        swapped = False

        def replace_ancestor_before_descending(path, flags, *args, **kwargs):
            nonlocal swapped
            if not swapped and Path(path).name == "parent":
                os.rename(alias, moved_alias)
                os.symlink(self.root / "attacker", alias)
                swapped = True
            return original_open(path, flags, *args, **kwargs)

        symlink_probe = self.root / "symlink-probe"
        try:
            os.symlink(self.root, symlink_probe)
        except (OSError, NotImplementedError) as exc:
            self.skipTest(f"Liens symboliques indisponibles : {exc}")
        else:
            symlink_probe.unlink()

        with patch(
            "papi_core.audit_archive.os.open",
            side_effect=replace_ancestor_before_descending,
        ):
            result = verify_archive(archive, self.client)

        self.assertTrue(swapped)
        self.assertTrue(result["verified"])
        self.assertEqual(result["event_count"], 1)

    def test_open_inspection_directory_closes_descriptor_when_fstat_fails(self):
        from papi_core import audit_archive

        directory_flag = getattr(os, "O_DIRECTORY", None)
        if directory_flag is None:
            self.skipTest("O_DIRECTORY indisponible sur cette plateforme.")
        archive = self.root / "fstat-failure"
        archive.mkdir(mode=0o700)
        parent_fd = os.open(self.root, os.O_RDONLY | directory_flag)
        real_open = os.open
        real_fstat = os.fstat
        real_close = os.close
        opened = []
        closed = []

        def capture_open(path, flags, *args, **kwargs):
            descriptor = real_open(path, flags, *args, **kwargs)
            opened.append(descriptor)
            return descriptor

        def fail_fstat(descriptor):
            if descriptor in opened:
                raise OSError("simulated fstat failure")
            return real_fstat(descriptor)

        def capture_close(descriptor):
            if descriptor in opened:
                closed.append(descriptor)
            return real_close(descriptor)

        try:
            with (
                patch("papi_core.audit_archive.os.open", side_effect=capture_open),
                patch("papi_core.audit_archive.os.fstat", side_effect=fail_fstat),
                patch("papi_core.audit_archive.os.close", side_effect=capture_close),
            ):
                with self.assertRaisesRegex(AuditArchiveError, "Impossible de vérifier"):
                    audit_archive._open_inspection_directory(
                        Path("fstat-failure"), require_private=True, dir_fd=parent_fd
                    )
        finally:
            real_close(parent_fd)

        self.assertEqual(opened, closed)

    def test_verification_rejects_duplicate_manifest_keys(self):
        self._create()
        path = self.archive / "manifest.json"
        original = path.read_bytes()
        path.write_bytes(original[:-1] + b',"version":1}')
        with self.assertRaises(AuditArchiveError):
            verify_archive(self.archive, self.client)

    def test_verification_rejects_symlinked_archive_files(self):
        self._create()
        archived_journal = self.archive / "journal.jsonl"
        archived_journal.unlink()
        os.symlink(self.journal, archived_journal)
        with self.assertRaises(AuditArchiveError):
            verify_archive(self.archive, self.client)

    def test_restore_pins_destination_parent_before_ancestor_is_replaced(self):
        self._create()
        base = self.root / "base"
        alias = base / "alias"
        parent = alias / "parent"
        parent.mkdir(parents=True)
        attacker_parent = self.root / "attacker" / "parent"
        attacker_parent.mkdir(parents=True)
        moved_alias = base / "alias-original"
        restored_path = parent / "restored.jsonl"
        original_open = os.open
        swapped = False

        def replace_ancestor_before_descending(path, flags, *args, **kwargs):
            nonlocal swapped
            if (
                not swapped
                and path == "parent"
                and kwargs.get("dir_fd") is not None
            ):
                os.rename(alias, moved_alias)
                os.symlink(self.root / "attacker", alias)
                swapped = True
            return original_open(path, flags, *args, **kwargs)

        with patch(
            "papi_core.audit_archive.os.open",
            side_effect=replace_ancestor_before_descending,
        ):
            result = restore_verified_archive(self.archive, restored_path, self.client)

        pinned_destination = moved_alias / "parent" / "restored.jsonl"
        self.assertTrue(swapped)
        self.assertTrue(result["restored"])
        self.assertTrue(pinned_destination.exists())
        self.assertFalse((attacker_parent / "restored.jsonl").exists())
        self.assertEqual(read_events(pinned_destination), read_events(self.journal))

    def test_restore_recreates_verified_private_journal(self):
        self._create()
        restored_path = self.root / "restored.jsonl"

        result = restore_verified_archive(self.archive, restored_path, self.client)

        self.assertTrue(result["restored"])
        self.assertEqual(read_events(restored_path), read_events(self.journal))
        self.assertEqual(restored_path.read_bytes(), (self.archive / "journal.jsonl").read_bytes())
        self.assertEqual(restored_path.stat().st_mode & 0o777, 0o600)

    def test_restore_never_deletes_or_overwrites_an_existing_target(self):
        self._create()
        target = self.root / "existing.jsonl"
        target.write_bytes(b"keep this file")

        with self.assertRaises(FileExistsError):
            restore_verified_archive(self.archive, target, self.client)

        self.assertEqual(target.read_bytes(), b"keep this file")

    def test_older_archive_remains_verifiable_after_a_new_checkpoint(self):
        self._create()
        self._append("event-2", "job.updated")
        anchor_audit_journal(
            self.client, self.journal, checkpoint_id="audit-checkpoint-2"
        )

        result = verify_archive(self.archive, self.client)

        self.assertTrue(result["verified"])
        self.assertEqual(result["checkpoint_id"], "audit-checkpoint-1")
        self.assertEqual(result["event_count"], 1)


    def test_inspect_archive_reports_complete_structure_without_claiming_verification(self):
        self._create()
        result = inspect_archive_recovery(self.archive, kind="archive-directory")
        self.assertEqual(result["status"], "structurally_complete_unverified")
        self.assertFalse(result["cryptographic_verification_performed"])
        self.assertFalse(result["automatic_recovery"])
        self.assertEqual(
            {entry["name"] for entry in result["entries"]},
            {"manifest.json", "journal.jsonl"},
        )

    def test_inspect_archive_finds_orphan_temporary_without_mutating_it(self):
        self._create()
        temporary = self.archive / ".journal.jsonl.orphan.tmp"
        temporary.write_bytes(b"partial archive")
        temporary.chmod(0o600)
        original = temporary.read_bytes()
        result = inspect_archive_recovery(self.archive, kind="archive-directory")
        self.assertEqual(result["status"], "incomplete")
        self.assertEqual(
            [item["name"] for item in result["temporary_candidates"]],
            [temporary.name],
        )
        self.assertTrue(result["temporary_candidates"][0]["safe_to_inspect"])
        self.assertEqual(temporary.read_bytes(), original)
        self.assertTrue(temporary.exists())

    def test_inspect_restore_target_reports_candidate_without_promoting_or_deleting(self):
        target = self.root / "recovered.jsonl"
        temporary = self.root / ".recovered.jsonl.orphan.tmp"
        temporary.write_bytes(b"partial journal")
        temporary.chmod(0o600)
        original = temporary.read_bytes()
        result = inspect_archive_recovery(target, kind="restore-target")
        self.assertEqual(result["status"], "temporary_candidates_review_required")
        self.assertEqual(result["target_state"], "absent")
        self.assertEqual(
            [item["name"] for item in result["temporary_candidates"]],
            [temporary.name],
        )
        self.assertFalse(result["automatic_recovery"])
        self.assertFalse(target.exists())
        self.assertEqual(temporary.read_bytes(), original)

    def test_inspect_restore_target_flags_symlink_candidate_as_unsafe(self):
        target = self.root / "linked.jsonl"
        temporary = self.root / ".linked.jsonl.fake.tmp"
        try:
            os.symlink(self.journal, temporary)
        except (OSError, NotImplementedError):
            self.skipTest("Liens symboliques indisponibles sur cette plateforme.")
        result = inspect_archive_recovery(target, kind="restore-target")
        self.assertEqual(result["status"], "temporary_candidates_review_required")
        self.assertEqual(result["temporary_candidates"][0]["kind"], "symlink")
        self.assertFalse(result["temporary_candidates"][0]["safe_to_inspect"])
        self.assertTrue(temporary.is_symlink())

    def test_inspect_restore_target_flags_overly_permissive_temporary(self):
        target = self.root / "private.jsonl"
        temporary = self.root / ".private.jsonl.orphan.tmp"
        temporary.write_bytes(b"partial journal")
        temporary.chmod(0o644)
        result = inspect_archive_recovery(target, kind="restore-target")
        self.assertFalse(result["temporary_candidates"][0]["safe_to_inspect"])
        self.assertFalse(result["automatic_recovery"])


    def test_inspection_pins_parent_before_ancestor_is_replaced(self):
        base = self.root / "base"
        alias = base / "alias"
        parent = alias / "parent"
        archive = parent / "archive"
        archive.mkdir(parents=True, mode=0o700)
        archive.chmod(0o700)
        for name, payload in (
            ("manifest.json", b"{}"),
            ("journal.jsonl", b"{}\n"),
        ):
            item = archive / name
            item.write_bytes(payload)
            item.chmod(0o600)

        attacker = self.root / "attacker"
        (attacker / "parent" / "archive").mkdir(parents=True, mode=0o700)
        (attacker / "parent" / "archive").chmod(0o700)
        moved_alias = base / "alias-original"
        original_open = os.open
        swapped = False

        def replace_ancestor_before_descending(path, flags, *args, **kwargs):
            nonlocal swapped
            if not swapped and Path(path).name == "parent":
                os.rename(alias, moved_alias)
                os.symlink(attacker, alias)
                swapped = True
            return original_open(path, flags, *args, **kwargs)

        with patch(
            "papi_core.audit_archive.os.open",
            side_effect=replace_ancestor_before_descending,
        ):
            result = inspect_archive_recovery(archive, kind="archive-directory")

        self.assertTrue(swapped)
        self.assertEqual(result["status"], "structurally_complete_unverified")
        self.assertEqual(
            {entry["name"] for entry in result["entries"]},
            {"manifest.json", "journal.jsonl"},
        )
        self.assertTrue(alias.is_symlink())


    def test_archive_creation_does_not_publish_partial_journal_after_interrupted_write(self):
        real_write = os.write
        calls = 0

        def partial_then_fail(descriptor, payload):
            nonlocal calls
            calls += 1
            if calls == 1:
                # The first write validates a private copy of the source journal.
                return real_write(descriptor, payload)
            if calls == 2:
                return real_write(descriptor, payload[: max(1, len(payload) // 2)])
            raise OSError("simulated interrupted archive write")

        with patch("papi_core.audit_archive.os.write", side_effect=partial_then_fail):
            with self.assertRaisesRegex(AuditArchiveError, "Écriture temporaire"):
                self._create()

        self.assertGreaterEqual(calls, 3)
        self.assertFalse(self.archive.exists())
        self.assertEqual(list(self.root.glob(f".{self.archive.name}.*.tmp")), [])

    def test_archive_creation_inspection_reports_orphan_after_temporary_cleanup_failure(self):
        real_unlink = os.unlink
        temporary_names = []

        def fail_archive_temporary_unlink(path, *args, **kwargs):
            if (
                kwargs.get("dir_fd") is not None
                and isinstance(path, str)
                and path.startswith(".journal.jsonl.")
                and path.endswith(".tmp")
            ):
                temporary_names.append(path)
                raise OSError("simulated archive temporary cleanup failure")
            return real_unlink(path, *args, **kwargs)

        with patch(
            "papi_core.audit_archive.os.unlink",
            side_effect=fail_archive_temporary_unlink,
        ):
            with self.assertRaisesRegex(AuditArchiveError, "rollback est incomplet"):
                self._create()

        self.assertEqual(len(temporary_names), 1)
        self.assertTrue(self.archive.is_dir())
        self.assertFalse((self.archive / "journal.jsonl").exists())
        inspection = inspect_archive_recovery(self.archive, kind="archive-directory")
        self.assertEqual(inspection["status"], "incomplete")
        self.assertEqual(
            [item["name"] for item in inspection["temporary_candidates"]],
            temporary_names,
        )
        self.assertFalse(inspection["automatic_recovery"])
        self.assertTrue((self.archive / temporary_names[0]).is_file())

    def test_archive_creation_preserves_evidence_when_rollback_unlink_fails(self):
        from papi_core import audit_archive

        real_write_at = audit_archive._write_new_private_file_at
        real_unlink = os.unlink
        rollback_directory_fd = None

        def fail_manifest_write(directory_fd, name, payload):
            nonlocal rollback_directory_fd
            if name == "manifest.json":
                raise AuditArchiveError("simulated manifest publication failure")
            rollback_directory_fd = directory_fd
            return real_write_at(directory_fd, name, payload)

        def fail_journal_rollback(path, *args, **kwargs):
            if (
                path == "journal.jsonl"
                and rollback_directory_fd is not None
                and kwargs.get("dir_fd") == rollback_directory_fd
            ):
                raise OSError("simulated archive rollback unlink failure")
            return real_unlink(path, *args, **kwargs)

        with (
            patch(
                "papi_core.audit_archive._write_new_private_file_at",
                side_effect=fail_manifest_write,
            ),
            patch(
                "papi_core.audit_archive.os.unlink",
                side_effect=fail_journal_rollback,
            ),
        ):
            with self.assertRaisesRegex(AuditArchiveError, "rollback est incomplet"):
                self._create()

        self.assertTrue(self.archive.is_dir())
        self.assertTrue((self.archive / "journal.jsonl").is_file())
        inspection = inspect_archive_recovery(self.archive, kind="archive-directory")
        self.assertEqual(inspection["status"], "incomplete")
        self.assertEqual(
            {entry["name"] for entry in inspection["entries"]},
            {"journal.jsonl"},
        )
        self.assertFalse(inspection["automatic_recovery"])

    def test_restore_rolls_back_when_post_publication_journal_validation_fails(self):
        from papi_core import audit_archive

        self._create()
        restored_path = self.root / "post-publication-invalid.jsonl"
        real_verify = audit_archive._verify_journal_bytes
        calls = 0

        def fail_restored_validation(raw):
            nonlocal calls
            calls += 1
            if calls == 1:
                # Archive verification succeeds before the destination is published.
                return real_verify(raw)
            raise AuditArchiveError("simulated restored journal validation failure")

        with patch(
            "papi_core.audit_archive._verify_journal_bytes",
            side_effect=fail_restored_validation,
        ):
            with self.assertRaisesRegex(
                AuditArchiveError, "restored journal validation failure"
            ):
                restore_verified_archive(self.archive, restored_path, self.client)

        self.assertEqual(calls, 2)
        self.assertFalse(restored_path.exists())
        self.assertTrue(Path(f"{restored_path}.lock").is_file())
        inspection = inspect_archive_recovery(restored_path, kind="restore-target")
        self.assertEqual(inspection["target_state"], "absent")
        self.assertEqual(inspection["temporary_candidates"], [])
        self.assertFalse(inspection["automatic_recovery"])


if __name__ == "__main__":
    unittest.main()
