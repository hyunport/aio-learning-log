"""표준 라이브러리와 같은 폴더의 사용자 모듈을 Import한다."""

from datetime import date, timedelta

from travel_math import daily_budget

start = date.today()
end = start + timedelta(days=2)
print({"start": start.isoformat(), "end": end.isoformat(), "daily_budget": daily_budget(300_000, 3)})

