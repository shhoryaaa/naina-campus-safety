import numpy as np
from src.detector import PersonTracker


class T:  # mimics a torch tensor
    def __init__(self, a): self.a = np.array(a)
    def cpu(self): return self
    def numpy(self): return self.a


class FakeModel:
    def __init__(self, frames): self.frames, self.i, self.predictor = frames, 0, object()
    def track(self, frame, **kw):
        assert kw["classes"] == [0]  # person only
        ids = self.frames[self.i]; self.i += 1
        boxes = type("B", (), {})()
        if ids:
            boxes.id, boxes.xyxy, boxes.conf = T(ids), T([[0, 0, 10, 20]] * len(ids)), T([0.9] * len(ids))
        else:
            boxes.id = None
        return [type("R", (), {"boxes": boxes})()]


def test_ids_assigned_and_empty_frames():
    t = PersonTracker(model=FakeModel([[3, 7], []]))
    out = t.process(np.zeros((50, 50, 3), np.uint8))
    assert [o[0] for o in out] == [3, 7] and out[0][2] > 0.5
    assert t.process(np.zeros((50, 50, 3), np.uint8)) == []


def test_session_reset_drops_state():
    t = PersonTracker(model=FakeModel([[1]]))
    t.process(np.zeros((50, 50, 3), np.uint8)); t.reset()
    assert t.model.predictor is None
