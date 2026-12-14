# LangGraph StateGraph

`01_state_graph.py`에서는 상태를 다음 Node가 읽고 갱신하며, 조건 Edge가 Tool 실행·Review·종료 경로를 선택하는 방법을 배웁니다.

```text
START → decide → tools → review → END
```

반복형 프로젝트에서는 `iteration`을 상태에 포함해 무한 순환을 막습니다.

