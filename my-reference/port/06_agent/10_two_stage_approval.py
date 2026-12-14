"""실행 계획 확인과 비용·파괴 작업의 최종 승인을 분리한다."""

from dataclasses import dataclass


@dataclass
class TwoStageApproval:
    proposal_approved: bool = False
    execution_approved: bool = False

    def can_execute(self, destructive: bool) -> bool:
        if not self.proposal_approved:
            return False
        return self.execution_approved if destructive else True


approval = TwoStageApproval(proposal_approved=True)
print({"조회": approval.can_execute(False), "예약취소": approval.can_execute(True)})

