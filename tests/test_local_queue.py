import pytest
import tempfile
import os
from datetime import datetime
from bot.services.local_queue import LocalQueue
from bot.models import Spend


def test_enqueue_and_fetch():
    with tempfile.TemporaryDirectory() as tmpdir:
        db = os.path.join(tmpdir, "queue.db")
        q = LocalQueue(db_path=db)
        spend = Spend(amount=500, category="Test", person="Santana", timestamp=datetime.now())
        q.enqueue(spend)
        pending = q.fetch_pending()
        assert len(pending) == 1
        assert pending[0].amount == 500
        q.mark_done(pending[0].id)
        assert len(q.fetch_pending()) == 0