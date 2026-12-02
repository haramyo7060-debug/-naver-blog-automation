# 네이버 블로그 자동화

매일 한국시간 오전 7시 실행을 목표로 하는 콘텐츠 초안 생성기입니다. 네이버 자동 게시 기능은 포함하지 않습니다.

## 설정
GitHub Settings → Secrets and variables → Actions에 OPENAI_API_KEY, NAVER_CLIENT_ID, NAVER_CLIENT_SECRET을 등록합니다. 네이버 검색광고 API 사용 시 NAVER_AD_CUSTOMER_ID, NAVER_AD_ACCESS_LICENSE, NAVER_AD_SECRET_KEY도 등록합니다.

Actions의 Blog drafts에서 Run workflow로 수동 실행할 수 있습니다. 결과는 실행 페이지의 Artifacts에서 받습니다. API 호출은 별도 비용이 발생할 수 있습니다. 초안의 출처와 정책 확정 여부는 발행 전에 확인해야 합니다.
