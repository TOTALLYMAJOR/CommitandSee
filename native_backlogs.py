"""Read only recognized backlog blobs at the exact monitored Git revision."""
import io
import json
import re

from git_metrics import GitError


LIMIT = 8 * 1024 * 1024
ROOTS = ("backlog.json", "tasks.json")
STORE = ".dev/tasks"
STATES = {"active": "active", "open": "active", "in_progress": "active",
          "blocked": "blocked", "paused": "paused", "staged": "staged",
          "completed": "closed", "closed": "closed", "cancelled": "closed",
          "deferred_with_authority": "closed"}


def _blobs(git, head):
    if not isinstance(head, str) or not re.fullmatch(r"[0-9a-f]{40}(?:[0-9a-f]{24})?", head):
        raise ValueError
    listing = git.run("ls-tree", "-rz", head, "--", "devctl.yaml", STORE, *ROOTS, limit=512 * 1024)
    objects = {}
    for entry in listing.split(b"\0"):
        if not entry:
            continue
        header, name = entry.split(b"\t", 1)
        name = name.decode()
        if name.endswith("/.gitkeep"):
            continue
        mode, kind, oid = header.split()
        if mode not in (b"100644", b"100755") or kind != b"blob" or len(objects) >= 1002:
            raise ValueError
        if name not in (*ROOTS, "devctl.yaml") and not re.fullmatch(
                r"\.dev/tasks/(active|blocked|completed)/[A-Za-z0-9_.-]+\.json", name):
            raise ValueError
        objects[name] = oid
    if not objects:
        return {}
    stream = io.BytesIO(git.run("cat-file", "--batch", input_data=b"\n".join(objects.values()) + b"\n", limit=LIMIT))
    parsed = {}
    for name, oid in objects.items():
        actual, kind, size = stream.readline().split()
        if actual != oid or kind != b"blob" or not size.isdigit() or int(size) > LIMIT:
            raise ValueError
        parsed[name] = json.loads(stream.read(int(size)))
        if stream.read(1) != b"\n":
            raise ValueError
    return parsed


def discover(git, head, *, progress=False):
    """Return only whitelisted metadata. Never execute manifests or follow their paths."""
    try:
        files = _blobs(git, head)
        if not files:
            return [], "No supported committed task source found"
        records = []
        if "devctl.yaml" in files:
            control = files.pop("devctl.yaml")
            spec = control["spec"]
            declarations = spec["planes"]["intent"]["backlog"]["sources"]
            if (control["kind"] != "DevelopmentControlPlane"
                    or control["apiVersion"] != "devctl.design-intelligence/v2"
                    or spec["tasks"]["root"] != STORE or len(declarations) != 1 or len(files) > 1000
                    or declarations[0].get("role") != "active"
                    or declarations[0].get("path") != STORE
                    or declarations[0].get("parser") != "task-store"):
                raise ValueError
            for path, task in files.items():
                if (not path.startswith(STORE + "/") or task["schemaVersion"] not in (2, 3)
                        or path.rsplit("/", 1)[1] != task["id"] + ".json"):
                    raise ValueError
                records.append((path, task))
        elif len(files) == 1 and next(iter(files)) in ROOTS:
            path, payload = next(iter(files.items()))
            items = payload["tasks"] if isinstance(payload, dict) else payload
            if not isinstance(items, list) or len(items) > 1000:
                raise ValueError
            records = [(path, item) for item in items]
        else:
            raise ValueError
        tasks = {}
        for path, task in records:
            native, title, status = task["id"], task["title"], task["status"]
            if (type(native) not in (str, int) or not str(native).strip() or len(str(native)) > 160
                    or str(native) in tasks or not isinstance(title, str) or not title.strip()
                    or not isinstance(status, str) or not status.strip() or len(status) > 80):
                raise ValueError
            tasks[str(native)] = dict(path=path, native_state=status, title=title[:300],
                                      state=STATES.get(status.lower(), "unknown"),
                                      activity=task.get("last_activity_at"))
            if progress:
                keys = [k for k in ('dependencies', 'depends_on', 'dependsOn') if k in task]
                deps = task[keys[0]] if len(keys) == 1 else None
                valid = (isinstance(deps, list) and len(deps) <= 32 and
                         all(type(d) in (str, int) and 0 < len(str(d)) <= 160 for d in deps))
                tasks[str(native)].update(dependencies=list(map(str, deps)) if valid else None,
                                          evidence=bool(task.get('evidence')))
        if not tasks:
            return [], "No task records to validate"
        return list(tasks.items()), ""
    except (GitError, OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError, IndexError):
        return [], "Backlog unreadable, ambiguous, over budget or unsupported"
