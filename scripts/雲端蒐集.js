// 不靠 Josh 的電腦：在雲端用內建的 Playwright 跑 瀏覽器蒐集.js（未登入、只讀、不花錢）。Josh 12-26 晚上允許雲端連 www.threads.com。
//   node scripts/雲端蒐集.js 蒐集 <輸出檔> 我媽說 同事說 …          輸出檔直接給 爆文庫.py 收原文
//   node scripts/雲端蒐集.js 查留言 <輸出檔> hange440:代碼 kp888168:代碼 …
//   node scripts/雲端蒐集.js 查自家 <輸出檔> <日期>                輸出檔一行一篇，追加到 紀錄/自家互動.jsonl
//   node scripts/雲端蒐集.js 看串文 紀錄/讀意思/<日期>_串文.json $(python3 -I scripts/爆文庫.py 串文清單 <日期>)   作者接在自己貼文底下的文字和連結、個人頁自我介紹，爆文庫.py 待讀會一起印出來
// 沒抓到的詞會自動再試一次，還是沒有就列在「失敗」。
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
const [mode, out, ...args] = process.argv.slice(2);
(async () => {
  if (!['蒐集', '查留言', '查自家', '看串文'].includes(mode) || !out) throw new Error('用法見檔頭');
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage();
    await page.goto('https://www.threads.com/@hange440', { timeout: 60000, waitUntil: 'domcontentloaded' });
    await page.evaluate(fs.readFileSync(path.join(__dirname, '瀏覽器蒐集.js'), 'utf8'));
    const text = await page.evaluate(async ([mode, args]) => {
      if (mode === '蒐集') {
        await 蒐集(args);
        const again = 結果.失敗; 結果.失敗 = [];
        if (again.length) { await 停(5000); await 蒐集(again); }
        return JSON.stringify({ 爆文: 結果.爆文, 失敗: 結果.失敗 });
      }
      if (mode === '查自家') { await 查自家(); return 匯出自家(args[0]) + '\n'; }
      if (mode === '看串文') {
        const list = args.map((a) => a.split(':'));
        await 看串文(list);
        const again = 結果.失敗; 結果.失敗 = [];
        if (again.length) { await 停(5000); await 看串文(again.map((a) => a.split(':'))); }
        return JSON.stringify({ 串文: 結果.串文, 介紹: 結果.介紹, 失敗: 結果.失敗 });
      }
      const posts = {};
      for (const a of args) { const [u, c] = a.split(':'); (posts[u] = posts[u] || []).push(c); }
      await 查留言(posts);
      return JSON.stringify({ 留言: 結果.留言, 失敗: 結果.失敗 });
    }, [mode, args]);
    fs.writeFileSync(out, text);
    const r = await page.evaluate(() => [Object.keys(結果.爆文).length, Object.keys(結果.留言).length, 結果.失敗]);
    console.log(`爆文 ${r[0]} 篇、留言頁 ${r[1]} 篇、失敗 ${r[2].length}：${r[2].join('、')}`);
  } finally { await browser.close(); }
})().catch((e) => { console.error(e.message); process.exit(1); });
