"""Start a temporary loopback history preview. Ctrl+C stops it."""
from argparse import Namespace
from pathlib import Path
import sys
import tempfile


def preview(root, stop_event=None):
    import git_dashboard as app
    import portable_launcher

    config = app.read_config(Namespace(command='serve', repo=[str(root)], config=None, ref=None))
    with tempfile.TemporaryDirectory(prefix='commitandsee-preview-') as state:
        path = Path(state)/'observations.json'
        app.validate_state_destination(None, path)
        portable_launcher.serve(config, None, path, history=True, stop_event=stop_event)


if __name__ == '__main__':
    sys.dont_write_bytecode = True
    preview(Path(__file__).resolve().parent)
