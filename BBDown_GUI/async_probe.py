"""Run CLI capability probes without blocking the Qt event loop."""
from concurrent.futures import ThreadPoolExecutor
from PyQt5.QtCore import QObject, pyqtSignal
from PyQt5 import sip
from BBDown_GUI.compat import probe, Profile


class ProbeService(QObject):
    completed = pyqtSignal(object)

    def __init__(self):
        super().__init__()
        self.pool = ThreadPoolExecutor(max_workers=2)
        self.pending = {}
        self.completed.connect(self._deliver)

    def request(self, path, owner, callback):
        key = str(path)
        if key in self.pending:
            self.pending[key].append((owner, callback))
            return
        self.pending[key] = [(owner, callback)]
        future = self.pool.submit(probe, path)

        def done(f):
            try:
                profile = f.result()
            except Exception:
                profile = Profile()
            self.completed.emit((key, profile))

        future.add_done_callback(done)

    def _deliver(self, result):
        key, profile = result
        for owner, callback in self.pending.pop(key, []):
            if not sip.isdeleted(owner) and owner.isVisible():
                callback(profile)


_service = None


def request_probe(path, owner, callback):
    global _service
    if _service is None:
        _service = ProbeService()
    _service.request(path, owner, callback)
