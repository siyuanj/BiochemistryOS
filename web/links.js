// Standalone links page (links.html): the classmate and alumni works from data/peers.json, packed into
// data.js by tools/build.py, plus how to add a work by pull request. Shares the app's language setting.
(function () {
  'use strict';
  const REPO = 'https://github.com/siyuanj/biochem-metabolic-network';
  const EDIT = REPO + '/edit/main/data/peers.json';
  const GUIDE = REPO + '/blob/main/CONTRIBUTING.md#12-加一条友链';

  const P = (window.NETWORK_DATA && window.NETWORK_DATA.peers) || null;
  const params = new URLSearchParams(location.search);
  let lang = ['zh', 'en'].includes(params.get('lang')) ? params.get('lang') : null;
  if (!lang) { try { lang = localStorage.getItem('mn-lang'); } catch (e) { lang = null; } }
  if (!['zh', 'en'].includes(lang)) lang = 'zh';
  let filter = 'all';

  const S = {
    zh: {
      title: '友链 · BiochemistryOS', eyebrow: 'Since 2018 · 清华生化(2)大作业', h1: '历届与同届同学作品',
      since: '作业演进脉络', works: '作品', all: '全部', live: '在线网页', repo: '仅仓库', none: '该分类下暂无条目。',
      visit: '访问网页 ↗', github: 'GitHub 仓库 ↗', back: '← 返回 BiochemistryOS', other: 'EN',
      prTitle: '欢迎 Pull Request',
      prLead: '你做的生化(2)代谢网络作品也可以加进来：链接放在这一页和 BiochemistryOS 的“友链”窗口里。',
      prSteps: [
        '在 GitHub 上打开 <a href="' + EDIT + '" target="_blank" rel="noopener">data/peers.json</a>（点铅笔图标编辑，GitHub 会自动帮你 fork）。',
        '在 <code>works</code> 里照下面的格式加一条：<code>web_url</code> 没有在线网页就写空字符串，<code>summary</code> 中英文各一句，只写作品本身，不写成员姓名。',
        '提交 Pull Request。仓库的检查会自动校验格式，合并后本页和“友链”窗口会随网站一起更新。',
      ],
      prMore: '字段说明见', prGuide: 'CONTRIBUTING.md 第 12 节', prEdit: '编辑 peers.json ↗', prRepo: '本项目源码 ↗',
    },
    en: {
      title: 'Links · BiochemistryOS', eyebrow: 'Since 2018 · Tsinghua Biochemistry II', h1: 'Classmate & alumni works',
      since: 'How the homework evolved', works: 'Works', all: 'All', live: 'Live sites', repo: 'Repository only', none: 'No entries in this filter.',
      visit: 'Visit site ↗', github: 'GitHub ↗', back: '← Back to BiochemistryOS', other: '中文',
      prTitle: 'Pull requests welcome',
      prLead: 'Built a metabolic network for this course too? Add it here: it will be listed on this page and in the Peers window of BiochemistryOS.',
      prSteps: [
        'Open <a href="' + EDIT + '" target="_blank" rel="noopener">data/peers.json</a> on GitHub (the pencil icon edits it; GitHub forks the repository for you).',
        'Add one entry to <code>works</code> in the format below. Leave <code>web_url</code> as an empty string if there is no live page; give one sentence in Chinese and one in English in <code>summary</code>, about the work, without member names.',
        'Open a pull request. The repository\'s check validates the format; once merged, this page and the Peers window update with the site.',
      ],
      prMore: 'Field reference:', prGuide: 'CONTRIBUTING.md, section 12', prEdit: 'Edit peers.json ↗', prRepo: 'Source of this project ↗',
    },
  };
  const TEMPLATE = [
    '{',
    '  "id": "your-handle",',
    '  "year": 2026,',
    '  "repo": "your-handle/your-repo",',
    '  "repo_url": "https://github.com/your-handle/your-repo",',
    '  "web_url": "https://your-handle.github.io/your-repo/",',
    '  "tags": ["Single-file", "Quiz"],',
    '  "summary": {',
    '    "zh": "一句话介绍你的作品。",',
    '    "en": "One sentence about your work."',
    '  }',
    '}',
  ].join('\n');

  const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const T = (obj) => (obj ? (obj[lang] || obj.en || obj.zh || '') : '');
  const safeUrl = (u) => (/^https:\/\//.test(u || '') ? u : '');

  function render() {
    const s = S[lang];
    document.documentElement.lang = lang === 'zh' ? 'zh' : 'en';
    document.title = s.title;
    document.getElementById('back').textContent = s.back;
    document.getElementById('lang').textContent = s.other;
    const page = document.getElementById('page');
    if (!P) { page.innerHTML = '<p class="empty">data.js did not load.</p>'; return; }
    const works = (P.works || []).slice().sort((a, b) => (b.year - a.year));
    const liveCount = works.filter((w) => w.web_url).length;
    const shown = works.filter((w) => (filter === 'live' ? !!w.web_url : filter === 'repo' ? !w.web_url : true));
    let html = `<header><div class="eyebrow">${esc(s.eyebrow)}</div><h1>${esc(s.h1)}</h1><p class="lead">${esc(T(P.about))}</p></header>`;
    if ((P.timeline || []).length) {
      html += `<h2>${esc(s.since)}</h2><div class="tl">`
        + P.timeline.map((m) => `<div><span class="yr">${esc(m.year)}</span><b>${esc(T(m.title))}</b><p>${esc(T(m.note))}</p></div>`).join('')
        + '</div>';
    }
    html += `<h2>${esc(s.works)}</h2><div class="seg" role="tablist">`
      + [['all', `${s.all} (${works.length})`], ['live', `${s.live} (${liveCount})`], ['repo', `${s.repo} (${works.length - liveCount})`]]
        .map(([k, label]) => `<button type="button" role="tab" aria-selected="${filter === k}" class="${filter === k ? 'on' : ''}" data-filter="${k}">${esc(label)}</button>`).join('')
      + '</div>';
    if (!shown.length) html += `<p class="empty">${esc(s.none)}</p>`;
    else {
      html += '<div class="grid">' + shown.map((w) => {
        const web = safeUrl(w.web_url);
        const repo = safeUrl(w.repo_url);
        return `<article class="${web ? 'live' : ''}">`
          + `<div class="top"><span class="yr-chip${w.year >= 2026 ? ' now' : ''}">${esc(w.year)}</span><span class="repo">${esc(w.repo)}</span></div>`
          + `<p>${esc(T(w.summary))}</p>`
          + ((w.tags || []).length ? `<div class="tags">${w.tags.map((g) => `<span>${esc(g)}</span>`).join('')}</div>` : '')
          + (w.notice ? `<p class="notice">${esc(T(w.notice))}</p>` : '')
          + '<div class="links">'
          + (web ? `<a class="btn primary" href="${esc(web)}" target="_blank" rel="noopener noreferrer">${esc(s.visit)}</a>` : '')
          + (repo ? `<a class="btn" href="${esc(repo)}" target="_blank" rel="noopener noreferrer">${esc(s.github)}</a>` : '')
          + '</div></article>';
      }).join('') + '</div>';
    }
    html += `<h2 id="pr">${esc(s.prTitle)}</h2><section class="pr"><p>${esc(s.prLead)}</p>`
      + `<ol>${s.prSteps.map((x) => `<li>${x}</li>`).join('')}</ol>`
      + `<pre>${esc(TEMPLATE)}</pre>`
      + `<p>${esc(s.prMore)} <a href="${GUIDE}" target="_blank" rel="noopener">${esc(s.prGuide)}</a></p>`
      + `<div class="links"><a class="btn primary" href="${EDIT}" target="_blank" rel="noopener">${esc(s.prEdit)}</a>`
      + `<a class="btn" href="${REPO}" target="_blank" rel="noopener">${esc(s.prRepo)}</a></div></section>`;
    if (P.disclaimer) html += `<footer>${esc(T(P.disclaimer))}</footer>`;
    page.innerHTML = html;
  }

  document.addEventListener('click', (ev) => {
    const b = ev.target.closest('[data-filter]');
    if (b) { filter = b.getAttribute('data-filter'); render(); return; }
    if (ev.target.closest('#lang')) {
      lang = lang === 'zh' ? 'en' : 'zh';
      try { localStorage.setItem('mn-lang', lang); } catch (e) { /* storage may be unavailable */ }
      render();
    }
  });
  render();
}());
