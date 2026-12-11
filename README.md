# tiktok reporter

automated reporting across multiple tiktok accounts using selenium.

## setup

1. export cookies per account (JSON) from a logged-in browser (Kiwi + Cookie-Editor)
2. add each as GitHub secret: COOKIES_ACCOUNT1, COOKIES_ACCOUNT2, ...
3. set repo variables: TARGET_URL, TARGET_LIVE, REPORT_MODE, REPORT_REASON
4. Actions tab -> TikTok Reporter -> Run workflow

## optional: vercel dashboard

1. import this repo to vercel
2. env: GH_TOKEN, GH_OWNER, GH_REPO
3. visit deployed URL, click trigger
