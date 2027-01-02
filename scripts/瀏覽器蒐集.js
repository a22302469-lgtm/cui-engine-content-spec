// 未登入的 Threads 資料抓取。貼進內建瀏覽器的 javascript_tool（先開 https://www.threads.com/@hange440），不花錢、不登入、不送出任何東西。
// 一次貼整份，再另外呼叫下面其中一個；時間長的先跑，再用第二次呼叫讀 window.結果。單次呼叫最多約 30 秒，所以不要 await 到底。
//   蒐集(['我媽說','同事說',…])        搜關鍵字，結果在 結果.爆文（代碼 → 作者、原文、讚、留言、轉分享、媒體 19=純文字 1=照片 2=影片 8=多圖）
//   查留言({hange440:['DhM9sYgFmpW',…],…})  自家貼文的真實讚數、留言數和「別人」的留言，在 結果.留言
//   查自家()                          四個主力帳號首頁上最近的主文（每帳號約 4 篇，再早的首頁不給，要用 查留言 補），約 40 秒
//   匯出自家('2026-12-25')            上面兩個跑完後，一篇一行，貼進 紀錄/自家互動.jsonl
//   看完成沒：結果.完成。拿資料：JSON.stringify(結果.爆文)＋'x'.repeat(120000)，超過大小會自動存成檔案，用程式讀，不用照抄。
// 韓文、英文搜得到，日文只有單一詞搜得到；中文搜尋會混到簡體、粵語、政治，要再篩（S-15）。
window.結果 = window.結果 || { 爆文: {}, 留言: {}, 完成: true, 失敗: [] };
window.讀頁 = async (path) => {
  const html = await (await fetch(path, { headers: { accept: 'text/html' } })).text();
  const out = {};
  const walk = (o) => {
    if (typeof o === 'string') {
      if (o.length > 200 && (o[0] === '{' || o[0] === '[')) { try { walk(JSON.parse(o)); } catch (e) { /* 不是 JSON 就跳過 */ } }
      return;
    }
    if (!o || typeof o !== 'object') return;
    if (Array.isArray(o)) { o.forEach(walk); return; }
    if (o.user && o.user.username && o.code && o.text_post_app_info) {
      const i = o.text_post_app_info;
      const parts = (i.text_fragments && i.text_fragments.fragments) || [];
      out[o.code] = {
        作者: o.user.username,
        原文: (o.caption && o.caption.text) || parts.map((f) => f.plaintext || '').join(''),
        讚: o.like_count, 留言: i.direct_reply_count,
        轉分享: (i.repost_count || 0) + (i.quote_count || 0) + (i.reshare_count || 0),
        連結: (i.link_preview_attachment && i.link_preview_attachment.url) || null,
        媒體: o.media_type, 時間: o.taken_at, 回覆給: i.reply_to_author ? i.reply_to_author.username : null,
      };
    }
    for (const k in o) walk(o[k]);
  };
  new DOMParser().parseFromString(html, 'text/html').querySelectorAll('script[type="application/json"]').forEach((s) => {
    if (s.textContent.includes('text_post_app_info')) { try { walk(JSON.parse(s.textContent)); } catch (e) { /* 壞掉的區塊跳過 */ } }
  });
  return out;
};
window.停 = (ms) => new Promise((r) => setTimeout(r, ms));
window.蒐集 = async (words) => {
  結果.完成 = false;
  for (const w of words) {
    try {
      const page = await 讀頁('/search?q=' + encodeURIComponent(w) + '&serp_type=default');
      if (!Object.keys(page).length) 結果.失敗.push(w);
      for (const c in page) if (!page[c].回覆給 && !結果.爆文[c]) 結果.爆文[c] = { ...page[c], 關鍵字: w };
    } catch (e) { 結果.失敗.push(w); }
    await 停(500);
  }
  結果.完成 = true;
};
window.查留言 = async (posts) => {
  結果.完成 = false;
  for (const user in posts) for (const code of posts[user]) {
    try {
      const page = await 讀頁(`/@${user}/post/${code}`);
      if (!page[code]) { 結果.失敗.push(code); continue; }
      // 貼文頁每則留言下面只附一部分回覆，要再開那則留言的頁面，我們的回覆才數得齊（12-26 查到少算）
      // 我們的回覆底下如果還有人回，也要再開一層（12-28）
      const opened = new Set([code]);
      for (let k = 0; k < 40; k++) {
        const c = Object.keys(page).find((x) => !opened.has(x) && page[x].回覆給 && (page[x].留言 > 0 || (page[x].作者 !== user && page[x].回覆給 === user)));
        if (!c) break;
        opened.add(c);
        try { Object.assign(page, await 讀頁(`/@${page[c].作者}/post/${c}`)); } catch (e) { 結果.失敗.push(c); }
        await 停(300);
      }
      const all = Object.values(page).filter((p) => p.回覆給);
      結果.留言[code] = {
        帳號: user, 讚: page[code].讚, 留言數: page[code].留言, 原文: page[code].原文.slice(0, 40),
        // 讀者回讀者的也收（12-28 重驗：炸雞文 13 讚的那則漏掉）
        別人留言: all.filter((p) => p.作者 !== user).map((p) => ({ 留言: p.原文, 讚: p.讚 })),
        看不到: Math.max(0, page[code].留言 - all.length), // 未登入只給一部分留言（12-28 炸雞文 9 則只看得到 5 則）；留言數含回覆的回覆，所以減全部抓到的（12-30 巡查：老鼠文 2＝讀者 1＋我們回 1，舊算法把我們的回覆當看不到）
        我們回覆: all.filter((p) => p.作者 === user && p.回覆給 !== user).map((p) => p.原文),
      };
    } catch (e) { 結果.失敗.push(code); }
    await 停(300);
  }
  結果.完成 = true;
};
// 作者在自己貼文底下接的串文和連結（12-30 第六次驗收：217 篇有 7 篇主文正常、串文在賣東西）
// 作者寫的全部留下，不用字表篩（12-31 第七次驗收：字表沒有「課程、報名、出售」漏掉 2 篇）；「回讀者」「引用自己」標在前面，每則最多 200 字
window.真連結 = (u) => { try { return (new URL(u).searchParams.get('u') || u).split('?')[0]; } catch (e) { return u; } };
// 也抓作者個人頁的自我介紹（1/2 第九次驗收：8 篇不該留的有 6 篇光看介紹就知道：立委、茶行、甜點店、賣貨便、app 官方）
window.看介紹 = async (user) => {
  const html = await (await fetch('/@' + user, { headers: { accept: 'text/html' } })).text();
  const m = new DOMParser().parseFromString(html, 'text/html').querySelector('meta[name=description],meta[property="og:description"]');
  if (!m) throw new Error('沒有介紹');
  return m.content.replace(/\.? ?See the latest conver.*$/s, '').replace(/^[^•]*Followers • [^•]*?Threads( • )?/, '');
};
window.看串文 = async (posts) => {
  結果.完成 = false; 結果.串文 = 結果.串文 || {}; 結果.介紹 = 結果.介紹 || {};
  for (const [user, code] of posts) {
    try {
      const page = await 讀頁(`/@${user}/post/${code}`);
      if (!page[code]) 結果.失敗.push(`${user}:${code}`);
      else 結果.串文[code] = Object.entries(page).filter(([c, p]) => p.作者 === user && (p.連結 || c !== code)).map(([c, p]) => ((c === code ? '' : (!p.回覆給 ? '［引用或推薦自己另一篇］' : p.回覆給 === user ? '' : '［回讀者］') + p.原文.slice(0, 200)) + (p.連結 ? ' ' + 真連結(p.連結) : '')).trim());
      if (!(user in 結果.介紹)) 結果.介紹[user] = await 看介紹(user);
    } catch (e) { 結果.失敗.push(`${user}:${code}`); }
    await 停(300);
  }
  結果.失敗 = [...new Set(結果.失敗)];
  結果.完成 = true;
};
window.主力 = ['hange440', 'kp888168', 'threadsengine01', 'yingwei.security'];
window.查自家 = async () => {
  結果.完成 = false;
  const posts = {};
  for (const user of 主力) {
    const page = await 讀頁('/@' + user);
    posts[user] = Object.keys(page).filter((c) => page[c].作者 === user && !page[c].回覆給);
    await 停(300);
  }
  await 查留言(posts);
};
window.匯出自家 = (day) => Object.entries(結果.留言).map(([c, v]) => JSON.stringify({
  日期: day, 貼文代碼: c, 帳號: v.帳號, 讚: v.讚, 別人留言: v.別人留言.length, 我們回覆: v.我們回覆.length, 看不到: v.看不到, 原文開頭: v.原文,
})).join('\n');
