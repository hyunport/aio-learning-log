from importlib import import_module

approval = import_module("05_human_approval")


def test_high_risk_action_requires_approval() -> None:
    action = approval.PendingAction("cancel_booking", {}, approval.Risk.HIGH)
    assert approval.execute(action) == "approval_required"


def test_approved_action_executes() -> None:
    action = approval.PendingAction("cancel_booking", {}, approval.Risk.HIGH, approved=True)
    assert approval.execute(action) == "executed:cancel_booking"

