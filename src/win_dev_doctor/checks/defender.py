from win_dev_doctor.models import BaseCheck, CheckResult, Status


class DefenderExclusionsCheck(BaseCheck):
    id = "defender"
    name = "Defender Exclusions"
    category = "performance"
    description = "Check whether dev folders have Windows Defender exclusions."
    order = 80

    def run(self) -> CheckResult:
        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary="Not implemented yet",
        )