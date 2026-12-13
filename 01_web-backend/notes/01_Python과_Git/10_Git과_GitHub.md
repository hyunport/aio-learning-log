# Git·GitHub와 변경 이력 관리

## 핵심 개념

### 핵심 개념

| 개념 | 초보자용 설명 |
| --- | --- |
| Git | 내 컴퓨터에서 파일 변경 이력을 관리하는 도구입니다. |
| GitHub | Git으로 관리한 프로젝트를 인터넷에 올리고 팀과 공유하는 서비스입니다. |
| Source Control | VS Code에서 Git 변경 파일을 보고 commit할 수 있는 화면입니다. |
| Commit | 현재 변경 내용을 하나의 저장 지점으로 남기는 것입니다. |
| Push | 내 컴퓨터의 commit을 GitHub에 올리는 것입니다. |
| Pull | GitHub의 최신 내용을 내 컴퓨터로 받는 것입니다. |
| Sync Changes | VS Code에서 Pull과 Push를 함께 처리하는 버튼입니다. |
| Branch | main과 분리된 작업 공간입니다. 팀원은 보통 자기 branch에서 작업합니다. |
| Pull Request | 내 branch 변경 내용을 main에 합쳐 달라고 요청하는 GitHub 기능입니다. |
| main 관리자 | 팀원의 Pull Request를 확인하고 main branch에 merge하는 담당자입니다. |
| Merge | branch의 변경 내용을 main에 합치는 작업입니다. |
| `.gitignore` | GitHub에 올리면 안 되는 파일을 제외하는 규칙 파일입니다. |

## Source Control 용어와 작업 흐름

### 전체 흐름

```text
폴더 열기
-> 파일 수정
-> Source Control 열기
-> 변경 파일 확인
-> diff 확인
-> stage
-> commit message 작성
-> commit
-> push 또는 sync
-> GitHub에서 확인
```

### 3. Source Control 화면에서 보이는 말

| 화면 문구 | 의미 | 무엇을 하면 되나요? |
| --- | --- | --- |
| No changes | 수정된 파일이 없습니다. | 파일을 수정한 뒤 다시 확인합니다. |
| Changes | 수정되었지만 아직 commit 준비는 안 된 파일입니다. | 파일을 클릭해 diff를 확인합니다. |
| Staged Changes | 다음 commit에 포함하기로 선택한 파일입니다. | 메시지를 작성하고 commit합니다. |
| Initialize Repository | 현재 폴더가 Git 저장소가 아닙니다. | 안내에 따라 저장소를 초기화합니다. |
| Publish Branch | 현재 branch를 GitHub에 처음 올릴 수 있습니다. | GitHub에 처음 올릴 때 사용합니다. |
| Sync Changes | GitHub와 내 PC의 변경 내용을 동기화합니다. | pull/push가 필요할 때 사용합니다. |

### 4. 파일 수정 후 변경 확인

예를 들어 `README.md`를 수정하면 Source Control 화면에 파일 이름이 나타납니다.

파일 이름을 클릭하면 변경 전후를 비교할 수 있습니다.

```text
왼쪽: 수정 전 내용
오른쪽: 수정 후 내용
초록색: 새로 추가된 줄
빨간색: 삭제된 줄
```

이 화면을 **diff**라고 부릅니다. commit하기 전에 반드시 diff를 확인합니다.

### 5. Stage 하기

stage는 “이 파일을 다음 commit에 포함하겠다”고 선택하는 단계입니다.

VS Code에서는 파일 이름 오른쪽의 `+` 버튼을 누릅니다.

```text
Changes
-> 파일 오른쪽 + 클릭
-> Staged Changes로 이동
```

초보자는 한 번에 모든 파일을 stage하기보다, 먼저 파일을 클릭해서 diff를 확인한 뒤 stage합니다.

### 6. Commit Message 작성

Source Control 상단의 메시지 입력 칸에 commit message를 작성합니다.

예시:

```text
docs: add Git practice README
test: add simple function test
fix: correct README image path
```

좋지 않은 예:

```text
수정
작업
final
update
```

왜 좋지 않을까요?

```text
나중에 봤을 때 무엇을 수정했는지 알 수 없기 때문입니다.
```

### 7. Commit 하기

메시지를 작성한 뒤 Commit 버튼을 누릅니다.

commit은 GitHub에 올리는 것이 아닙니다.

```text
commit:
  내 컴퓨터의 Git 이력에 저장합니다.

push:
  내 컴퓨터의 commit을 GitHub에 올립니다.
```

### 8. GitHub로 Push 하기

commit 후 GitHub로 올릴 때는 아래 버튼 중 하나가 보일 수 있습니다.

| 버튼 | 의미 |
| --- | --- |
| Publish Branch | 이 branch를 GitHub에 처음 올립니다. |
| Push | 내 commit을 GitHub에 올립니다. |
| Sync Changes | GitHub 최신 내용을 받고, 내 commit도 올립니다. |

혼자 실습할 때는 `Sync Changes`를 사용해도 괜찮습니다.

팀 프로젝트에서는 무조건 Sync를 누르기보다, 먼저 현재 branch와 변경 파일을 확인합니다.

### 11. 커밋 전 체크리스트

commit 버튼을 누르기 전에 아래를 확인합니다.

```text
[ ] 변경 파일을 클릭해 diff를 확인했습니다.
[ ] .env 파일이 포함되지 않았습니다.
[ ] .venv 폴더가 포함되지 않았습니다.
[ ] 실제 API key나 token이 README나 코드에 없습니다.
[ ] commit message가 무엇을 바꿨는지 설명합니다.
[ ] 실수로 생성된 __pycache__나 .pyc 파일이 없습니다.
```

### 12. 초보자가 기억할 한 문장

```text
파일 저장은 VS Code 저장이고, commit은 Git 저장이며, push는 GitHub 업로드입니다.
```

## 상태 확인 명령

### Git 설치 확인

```powershell
git --version
```

Git이 설치되어 있으면 버전이 출력됩니다.

버전이 출력되지 않으면 Git이 아직 설치되지 않았거나 PowerShell에서 Git을 찾지 못하는 상태입니다.

### 현재 상태 확인

```powershell
git status
```

확인할 수 있는 것:

```text
현재 branch
수정된 파일
새로 생긴 파일
stage된 파일
commit할 내용이 있는지
```

### 현재 branch 확인

```powershell
git branch
```

`*` 표시가 붙은 branch가 현재 작업 중인 branch입니다.

### 최근 commit 확인

```powershell
git log --oneline -5
```

최근 commit 5개를 한 줄씩 확인합니다.

### GitHub 원격 저장소 확인

```powershell
git remote -v
```

GitHub 저장소 주소가 연결되어 있는지 확인합니다.

### 변경 내용 확인

```powershell
git diff
```

VS Code에서는 변경 파일을 클릭하면 같은 내용을 화면으로 볼 수 있습니다.

### 꼭 기억할 것

```text
git status:
  지금 상태를 봅니다.

git branch:
  지금 어느 branch인지 봅니다.

git log --oneline -5:
  최근 commit을 봅니다.

git remote -v:
  GitHub와 연결되어 있는지 봅니다.
```

명령어로 바로 해결하려고 하기보다, 먼저 VS Code Source Control 화면에서 변경 파일과 branch를 확인합니다.
