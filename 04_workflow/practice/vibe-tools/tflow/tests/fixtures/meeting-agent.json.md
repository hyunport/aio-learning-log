# 68 Meeting agent (from day 66)

- **파일**: `meeting-agent.json`
- **노드 수**: 7개
- **연결 수**: 6개 (main 5개, AI 1개)

## 흐름도

```mermaid
flowchart TD
    n0["Meeting webhook<br/>[webhook]"]
    n1["Has notes?<br/>[if]"]
    n2["Reject empty<br/>[respondToWebhook]"]
    n3["Meeting notes agent<br/>[agent]"]
    n4["OpenAI chat model<br/>[lmChatOpenAi]"]
    n5["Build report<br/>[code]"]
    n6["Send result<br/>[respondToWebhook]"]
    n0 --> n1
    n1 -->|true| n3
    n1 -->|false| n2
    n4 -.->|model| n3
    n3 --> n5
    n5 --> n6
```
