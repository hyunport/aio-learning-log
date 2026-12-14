"""변수, 조건문, 반복문으로 여행 예산을 분류한다."""

budgets = [120_000, 350_000, 700_000]

for budget in budgets:
    if budget < 200_000:
        grade = "절약"
    elif budget < 500_000:
        grade = "일반"
    else:
        grade = "여유"
    print(f"{budget:,}원: {grade}")

