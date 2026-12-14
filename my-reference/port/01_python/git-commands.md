# Git 명령어

```powershell
git status                       # 변경 파일 확인
git add <파일>                   # 커밋할 파일 선택
git commit -m "변경 내용"        # 변경 이력 저장
git switch -c feature/example    # 브랜치 생성과 이동
git switch main                  # main으로 이동
git merge feature/example        # 작업 브랜치 병합
git log --oneline --graph --all  # 이력 확인
git remote -v                    # 연결된 원격 저장소 확인
git push -u origin feature/example # 새 브랜치를 원격에 게시
git fetch origin                 # 원격 이력만 가져오기
git pull --ff-only               # 불필요한 Merge Commit 없이 갱신
```

`git status`로 범위를 확인한 뒤 `add`와 `commit`을 실행합니다. 비밀값이 든 `.env`는 커밋하지 않습니다.

GitHub 협업에서는 작업 브랜치를 Push하고 Pull Request에서 변경·테스트 결과를 검토한 뒤 병합합니다.
