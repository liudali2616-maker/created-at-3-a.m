/* ============================================================
   User app prototype logic — state, navigation, view rendering.
   Mock data via DB, async stubs via GS.api.
   ============================================================ */
(function () {
  "use strict";

  var $ = function (sel, root) { return (root || document).querySelector(sel); };
  var $$ = function (sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); };

  var STORAGE_KEY = "gs_user_demo_v1";

  var state = {
    loggedIn: false,
    member: null,
    shelf: [],
    progress: {},
    fontSize: 18,
    theme: "paper",
    lastNovelId: null,
    lastReadNovelId: null,
    categoryId: "all",
    sort: "latest",
    keyword: ""
  };

  var current = "home";
  var historyStack = ["home"];
  var currentNovelId = null;
  var currentNovel = null;
  var currentChapters = [];
  var currentChapter = null;
  var pendingShelfAdd = null;
  var catalogChapters = [];
  var homeRendered = false;
  var libraryTimer = null;
  var searchTimer = null;

  /* ---------- persistence ---------- */
  function loadState() {
    try {
      var raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return;
      var saved = JSON.parse(raw);
      Object.keys(saved).forEach(function (k) {
        if (k in state) state[k] = saved[k];
      });
    } catch (e) { /* ignore corrupted demo state */ }
  }
  function saveState() {
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(state)); } catch (e) { /* ignore */ }
  }

  /* ---------- utils ---------- */
  function escapeHtml(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  }
  function formatCount(n) {
    if (n >= 10000) return (n / 10000).toFixed(1) + " 万";
    return String(n);
  }
  function formatWords(n) {
    if (n >= 10000) return (n / 10000).toFixed(1) + " 万字";
    return n + " 字";
  }
  function hydrateIcons(root) {
    $$("[data-icon]", root || document).forEach(function (el) {
      var size = el.classList.contains("chev") ? 15 : (el.getAttribute("data-size") || 20);
      el.innerHTML = window.icon(el.getAttribute("data-icon"), size);
    });
  }
  function toast(msg) {
    var host = $("#phone-toast-host");
    var el = document.createElement("div");
    el.className = "phone-toast";
    el.innerHTML = window.icon("check-circle", 14) + "<span>" + escapeHtml(msg) + "</span>";
    host.appendChild(el);
    setTimeout(function () {
      el.classList.add("out");
      setTimeout(function () { el.remove(); }, 200);
    }, 2000);
  }
  function isInShelf(id) { return state.shelf.indexOf(id) > -1; }
  function progressOf(id) { return state.progress[id] || null; }

  /* ---------- navigation ---------- */
  var TAB_SCREENS = ["home", "library", "bookshelf", "mine"];

  function go(screen, opts) {
    opts = opts || {};
    var target = $('.screen[data-screen="' + screen + '"]');
    if (!target) return;
    $$(".screen").forEach(function (s) { s.classList.remove("active"); });
    target.classList.add("active");
    current = screen;

    $$("#proto-nav button").forEach(function (b) {
      b.classList.toggle("active", b.getAttribute("data-jump") === screen);
    });

    var tabbar = $("#tabbar");
    var showTab = TAB_SCREENS.indexOf(screen) > -1;
    tabbar.classList.toggle("visible", showTab);
    if (showTab) {
      $$(".tab").forEach(function (t) {
        t.classList.toggle("active", t.getAttribute("data-tab") === screen);
      });
    }

    var isPaper = screen === "reader" && state.theme !== "night";
    $("#phone-screen").setAttribute("data-mode", isPaper ? "paper" : "night");

    if (screen === "reader") {
      $("#reader-scroll").scrollTop = 0;
    } else {
      target.scrollTop = 0;
    }

    if (!opts.noHistory && historyStack[historyStack.length - 1] !== screen) {
      historyStack.push(screen);
    }
  }

  function back() {
    if (historyStack.length > 1) {
      historyStack.pop();
      var prev = historyStack[historyStack.length - 1];
      go(prev, { noHistory: true });
      if (prev === "bookshelf") renderBookshelf();
      if (prev === "mine") renderMine();
    } else {
      go("home", { noHistory: true });
    }
  }

  function handleJump(target) {
    if (target === "home") { renderHome(); go("home"); }
    else if (target === "library") { renderLibrary(); go("library"); }
    else if (target === "bookshelf") { renderBookshelf(); go("bookshelf"); }
    else if (target === "mine") { renderMine(); go("mine"); }
    else if (target === "search") { $("#search-input").value = ""; go("search"); renderSearchInitial(); setTimeout(function () { $("#search-input").focus(); }, 60); }
    else if (target === "detail") {
      var id = currentNovel ? currentNovel.id : (state.lastNovelId || "n1");
      openDetail(id);
    } else if (target === "reader") {
      var rid = currentNovel ? currentNovel.id : (state.lastNovelId || "n1");
      var p = progressOf(rid);
      openReader(rid, p ? p.seq : 1);
    } else if (target === "login") {
      go("mine", { noHistory: true });
      renderMine();
      openLoginSheet(null);
    }
  }

  function handleTab(tab) {
    if (tab === "home") { renderHome(); go("home", { noHistory: true }); }
    if (tab === "library") { renderLibrary(); go("library", { noHistory: true }); }
    if (tab === "bookshelf") { renderBookshelf(); go("bookshelf", { noHistory: true }); }
    if (tab === "mine") { renderMine(); go("mine", { noHistory: true }); }
  }

  /* ---------- cover art ---------- */
  function coverHtml(novel, extraClass) {
    return '<div class="cover ' + (extraClass || "") + ' theme-' + novel.theme + '">' +
      '<div class="cv-moon"></div><div class="cv-rule"></div>' +
      '<div class="cv-title">' + escapeHtml(novel.title) + '</div>' +
      '<div class="cv-author">' + escapeHtml(novel.author) + '</div>' +
      '<div class="cv-seal">夜</div>' +
      '</div>';
  }

  function novelCard(novel) {
    return '<button class="book-card" data-novel="' + novel.id + '">' +
      coverHtml(novel) +
      '<div class="book-card-title">' + escapeHtml(novel.title) + '</div>' +
      '<div class="book-card-sub">' + escapeHtml(novel.author) + ' · ' + escapeHtml(novel.category) + '</div>' +
      '<div class="book-card-tag"><span class="detail-tag">' + escapeHtml(novel.tags[0] || "") + '</span></div>' +
      '</button>';
  }

  function skeletonGrid() {
    var out = "";
    for (var i = 0; i < 4; i++) {
      out += '<div><div class="skeleton sk" style="width:100%;aspect-ratio:3/4;border-radius:5px"></div>' +
        '<div class="skeleton sk-line" style="width:70%;margin-top:10px"></div>' +
        '<div class="skeleton sk-line short" style="margin-top:7px;height:9px"></div></div>';
    }
    return out;
  }

  /* ---------- home ---------- */
  function renderHome(force) {
    var body = $("#home-body");
    if (homeRendered && !force) return;
    GS.api.home().then(function (data) {
      var html = "";
      var continueId = state.lastReadNovelId || state.lastNovelId;
      var p = continueId ? progressOf(continueId) : null;
      if (p) {
        var n = DB.findNovel(continueId);
        if (n) {
          html += '<button class="shelf-item continue-card" data-action="start-reading" data-novel-id="' + n.id + '">' +
            coverHtml(n) +
            '<div class="shelf-main">' +
            '<div class="shelf-name">继续阅读 · ' + escapeHtml(n.title) + '</div>' +
            '<div class="shelf-author">上次读到 第 ' + p.seq + ' 章 · 已读 ' + p.percent + '%</div>' +
            '<div class="shelf-progress"><div class="shelf-bar"><span style="width:' + p.percent + '%"></span></div></div>' +
            '</div></button>';
        }
      }

      var f = data.featured;
      html += '<div class="hero">' +
        '<div class="hero-copy">' +
        '<span class="hero-kicker">今夜精选 · ' + escapeHtml(f.category) + '</span>' +
        '<div class="hero-title">' + escapeHtml(f.title) + '</div>' +
        '<div class="hero-desc">' + escapeHtml(f.summary) + '</div>' +
        '<button class="hero-btn" data-action="start-reading" data-novel-id="' + f.id + '">' +
        '开始阅读 ' + window.icon("arrow-up-right", 13) + '</button>' +
        '</div>' +
        '<div class="hero-cover">' + coverHtml(f) + '</div>' +
        '</div>';

      html += '<div class="chips" style="margin-top:14px">' +
        '<button class="chip active" data-action="go-category" data-cat="all">全部</button>' +
        data.categories.slice(0, 5).map(function (c) {
          return '<button class="chip" data-action="go-category" data-cat="' + c.id + '">' + escapeHtml(c.name) + '</button>';
        }).join("") +
        '</div>';

      html += '<div class="section-head"><span class="section-title">最近上架</span>' +
        '<button class="section-more" data-action="go-library">全部 ' + window.icon("chevron-right", 13) + '</button></div>';
      html += '<div class="hscroll">' + data.latest.map(function (n) {
        return '<button class="hcard" data-novel="' + n.id + '">' + coverHtml(n) +
          '<div class="hcard-title">' + escapeHtml(n.title) + '</div>' +
          '<div class="hcard-sub">' + escapeHtml(n.category) + ' · ' + formatWords(n.wordCount) + '</div>' +
          '</button>';
      }).join("") + '</div>';

      html += '<div class="section-head"><span class="section-title">热门在读</span>' +
        '<button class="section-more" data-action="go-library">去书库 ' + window.icon("chevron-right", 13) + '</button></div>';
      html += '<div class="rank-list">' + data.hot.map(function (n, i) {
        return '<button class="rank-row" data-novel="' + n.id + '">' +
          '<span class="rank-no">' + String(i + 1).padStart(2, "0") + '</span>' +
          '<span class="rank-cover">' + coverHtml(n) + '</span>' +
          '<span class="rank-main">' +
          '<span class="rank-title">' + escapeHtml(n.title) + '</span>' +
          '<span class="rank-meta"><span>' + escapeHtml(n.author) + '</span><span class="dot">·</span>' +
          '<span>' + escapeHtml(n.category) + '</span><span class="dot">·</span>' +
          '<span>' + formatCount(n.views) + ' 阅读</span></span>' +
          '</span>' + window.icon("chevron-right", 15) + '</button>';
      }).join("") + '</div>';

      html += '<div class="section-head"><span class="section-title">今晚读点什么</span></div>' +
        '<p class="app-quote" style="padding-top:0">书库共 ' + DB.novels.length + ' 本，全部免费阅读。登录后可加入书架，随时接着读。</p>';

      body.innerHTML = html;
      homeRendered = true;
    }).catch(function () {
      body.innerHTML = '<div class="app-empty">' +
        '<div class="empty-mark">' + window.icon("alert-triangle", 26) + '</div>' +
        '<div class="app-empty-title">没能连上书房</div>' +
        '<div class="app-empty-desc">请检查网络后再试一次。</div>' +
        '<button class="btn btn-ghost" data-action="retry-home">重新加载</button>' +
        '</div>';
    });
  }

  /* ---------- library ---------- */
  function renderLibrary() {
    var grid = $("#library-grid");
    var chips = $("#library-chips");
    $("#sort-toggle").innerHTML = (state.sort === "latest" ? "最新上架" : "按热度") + " " + window.icon("chevron-down", 13);
    if (!chips.dataset.rendered) {
      chips.innerHTML = '<button class="chip ' + (state.categoryId === "all" ? "active" : "") + '" data-action="set-category" data-cat="all">全部</button>' +
        DB.categories.map(function (c) {
          return '<button class="chip ' + (state.categoryId === c.id ? "active" : "") + '" data-action="set-category" data-cat="' + c.id + '">' + escapeHtml(c.name) + '</button>';
        }).join("");
      chips.dataset.rendered = "1";
    }
    grid.innerHTML = '<div style="grid-column:1/-1;display:grid;grid-template-columns:1fr 1fr;gap:16px 15px">' + skeletonGrid() + '</div>';
    GS.api.listNovels({
      page: 1, size: 30, categoryId: state.categoryId,
      keyword: state.keyword, sort: state.sort
    }).then(function (res) {
      $("#library-count").textContent = "共 " + res.total + " 本";
      if (!res.records.length) {
        grid.innerHTML = '<div style="grid-column:1/-1" class="app-empty">' +
          '<div class="empty-mark">' + window.icon("search", 26) + '</div>' +
          '<div class="app-empty-title">没有找到这本书</div>' +
          '<div class="app-empty-desc">换个关键词，或者看看其他分类。</div>' +
          '<button class="btn btn-ghost" data-action="clear-filter">清除筛选</button>' +
          '</div>';
        return;
      }
      grid.innerHTML = res.records.map(novelCard).join("");
      $$("#library-chips .chip").forEach(function (b) {
        b.classList.toggle("active", b.getAttribute("data-cat") === state.categoryId);
      });
    }).catch(function () {
      grid.innerHTML = '<div style="grid-column:1/-1" class="app-empty"><div class="empty-mark">' +
        window.icon("alert-triangle", 26) + '</div><div class="app-empty-title">加载失败</div>' +
        '<button class="btn btn-ghost" data-action="retry-library">重试</button></div>';
    });
  }

  /* ---------- search ---------- */
  function renderSearchInitial() {
    var body = $("#search-body");
    var words = ["雾港", "悬疑", "沈砚", "长安", "月亮", "治愈", "守夜人", "海"];
    body.innerHTML = '<div class="section-head" style="margin-top:6px"><span class="section-title" style="font-size:14px">热门搜索</span></div>' +
      '<div class="hot-words">' + words.map(function (w) {
        return '<button class="hot-word" data-action="hot-search" data-word="' + escapeHtml(w) + '">' + escapeHtml(w) + '</button>';
      }).join("") + '</div>' +
      '<div class="guest-hint">' + window.icon("search", 16) +
      '<span>试试搜「雾港」，或者输入作者名。</span></div>';
  }

  function doSearch(kw) {
    var body = $("#search-body");
    if (!kw) { renderSearchInitial(); return; }
    body.innerHTML = '<div class="loading-wrap">' +
      '<div class="skeleton sk-line" style="width:40%"></div>' +
      '<div class="skeleton" style="height:76px;border-radius:8px"></div>' +
      '<div class="skeleton" style="height:76px;border-radius:8px"></div></div>';
    GS.api.listNovels({ page: 1, size: 20, keyword: kw, sort: "hot" }).then(function (res) {
      if (!res.records.length) {
        body.innerHTML = '<div class="app-empty">' +
          '<div class="empty-mark">' + window.icon("search", 26) + '</div>' +
          '<div class="app-empty-title">没有找到「' + escapeHtml(kw) + '」</div>' +
          '<div class="app-empty-desc">试试书名、作者或标签，比如「悬疑」「沈砚」。</div>' +
          '</div>';
        return;
      }
      body.innerHTML = '<div class="section-head" style="margin-top:2px">' +
        '<span class="section-title" style="font-size:14px">找到 ' + res.total + ' 本</span></div>' +
        '<div class="result-list">' + res.records.map(function (n) {
          return '<button class="result-row" data-novel="' + n.id + '">' + coverHtml(n) +
            '<span class="result-main"><span class="result-title">' + escapeHtml(n.title) + '</span>' +
            '<span class="result-meta">' + escapeHtml(n.author) + ' · ' + escapeHtml(n.category) + ' · ' + formatWords(n.wordCount) + '</span>' +
            '<span class="result-desc">' + escapeHtml(n.summary) + '</span></span></button>';
        }).join("") + '</div>';
    }).catch(function () {
      body.innerHTML = '<div class="app-empty"><div class="empty-mark">' + window.icon("alert-triangle", 26) +
        '</div><div class="app-empty-title">搜索失败</div><div class="app-empty-desc">请稍后再试。</div></div>';
    });
  }

  /* ---------- detail ---------- */
  function openDetail(novelId) {
    if (!novelId) return;
    currentNovelId = novelId;
    state.lastNovelId = novelId;
    saveState();
    go("detail");
    var body = $("#detail-body");
    body.innerHTML = '<div class="loading-wrap" style="padding-top:20px">' +
      '<div class="skeleton" style="height:200px;border-radius:14px"></div>' +
      '<div class="skeleton sk-line" style="width:50%"></div>' +
      '<div class="skeleton sk-line"></div>' +
      '<div class="skeleton sk-line short"></div></div>';
    Promise.all([GS.api.getNovel(novelId), GS.api.getChapters(novelId)]).then(function (rs) {
      currentNovel = rs[0];
      currentChapters = rs[1];
      renderDetail();
    }).catch(function (err) {
      body.innerHTML = '<div class="app-empty" style="padding-top:80px">' +
        '<div class="empty-mark">' + window.icon("alert-triangle", 26) + '</div>' +
        '<div class="app-empty-title">' + escapeHtml(err.message || "加载失败") + '</div>' +
        '<button class="btn btn-ghost" data-action="back">返回</button></div>';
    });
  }

  function renderDetail() {
    if (!currentNovel) return;
    var n = currentNovel;
    var p = progressOf(n.id);
    var inShelf = isInShelf(n.id);
    var readLabel = p ? ("续读 第 " + p.seq + " 章") : "开始阅读";
    var reco = DB.novels.filter(function (x) {
      return x.id !== n.id && (x.categoryId === n.categoryId || x.tags.some(function (t) { return n.tags.indexOf(t) > -1; }));
    });
    if (reco.length < 4) {
      reco = reco.concat(DB.novels.filter(function (x) { return x.id !== n.id && reco.indexOf(x) < 0; }));
    }
    reco = reco.slice(0, 5);

    var html = '<div class="detail-top">' +
      '<div class="detail-nav">' +
      '<button class="icon-btn" data-action="back" aria-label="返回">' + window.icon("chevron-left", 18) + '</button>' +
      '<button class="icon-btn" data-action="more" aria-label="更多">' + window.icon("more-horizontal", 18) + '</button>' +
      '</div>' +
      '<div class="detail-main">' +
      '<div class="detail-cover">' + coverHtml(n) + '</div>' +
      '<div class="detail-info">' +
      '<div class="detail-title">' + escapeHtml(n.title) + '</div>' +
      '<div class="detail-author">' + escapeHtml(n.author) + ' 著 · ' + escapeHtml(n.category) + '</div>' +
      '<div class="detail-tags">' + n.tags.map(function (t) {
        return '<span class="detail-tag">' + escapeHtml(t) + '</span>';
      }).join("") + '</div>' +
      '</div></div>' +
      '<div class="detail-stats">' +
      '<div class="detail-stat"><b>' + formatWords(n.wordCount) + '</b><span>字数</span></div>' +
      '<div class="detail-stat"><b>' + n.chapterCount + ' 章</b><span>章节</span></div>' +
      '<div class="detail-stat"><b>' + formatCount(n.views) + '</b><span>阅读</span></div>' +
      '</div>' +
      '</div>' +
      '<div class="detail-actions">' +
      '<button class="btn btn-shelf ' + (inShelf ? "on" : "") + '" data-action="toggle-shelf" data-novel-id="' + n.id + '">' +
      window.icon(inShelf ? "bookmark-check" : "bookmark", 16) + (inShelf ? "已在书架" : "加入书架") + '</button>' +
      '<button class="btn btn-read" data-action="start-reading" data-novel-id="' + n.id + '">' +
      window.icon("book-open", 16) + readLabel + '</button>' +
      '</div>' +
      '<p class="detail-summary clamp" id="detail-summary">' + escapeHtml(n.summary) + '</p>' +
      '<button class="summary-toggle" data-action="toggle-summary">展开简介</button>' +
      '<div class="section-head"><span class="section-title">目录</span>' +
      '<button class="section-more" data-action="open-catalog">共 ' + currentChapters.length + ' 章 ' +
      window.icon("chevron-right", 13) + '</button></div>' +
      '<div class="catalog-preview">' + currentChapters.slice(0, 6).map(function (c) {
        return '<button class="catalog-row" data-chapter="' + c.seq + '">' +
          '<span class="catalog-seq">' + String(c.seq).padStart(2, "0") + '</span>' +
          '<span class="catalog-name">' + escapeHtml(c.title) + '</span>' +
          '<span class="catalog-words">' + c.wordCount + ' 字</span></button>';
      }).join("") + '</div>';

    if (reco.length) {
      html += '<div class="reco-title">读过这本的人也在读</div><div class="hscroll reco-strip">' +
        reco.map(function (x) {
          return '<button class="hcard" data-novel="' + x.id + '">' + coverHtml(x) +
            '<div class="hcard-title">' + escapeHtml(x.title) + '</div>' +
            '<div class="hcard-sub">' + escapeHtml(x.author) + '</div></button>';
        }).join("") + '</div>';
    }

    $("#detail-body").innerHTML = html;
  }

  /* ---------- reader ---------- */
  function openReader(novelId, seq) {
    if (!novelId) return;
    currentNovelId = novelId;
    seq = Number(seq) || 1;
    go("reader");
    var bodyEl = $("#reader-body");
    bodyEl.innerHTML = '<p style="text-indent:0;opacity:.45">正在翻开这一章…</p>';
    GS.api.getChapter(novelId + "-c" + seq).then(function (ch) {
      currentChapter = ch;
      renderReader(ch);
    }).catch(function (err) {
      bodyEl.innerHTML = '<p style="text-indent:0">' + escapeHtml(err.message || "章节加载失败") + '</p>';
    });
  }

  function renderReader(ch) {
    $("#reader-novel-title").textContent = ch.novelTitle;
    $("#reader-top-sub").textContent = "第 " + ch.seq + " 章 / 共 " + ch.totalChapters + " 章";
    $("#reader-title").textContent = ch.title;
    $("#reader-meta").textContent = "第 " + ch.seq + " 章 · " + ch.wordCount.toLocaleString() + " 字";
    var paragraphs = String(ch.content).split("\n").filter(function (x) { return x.trim(); });
    $("#reader-body").innerHTML = paragraphs.map(function (t) {
      return "<p>" + escapeHtml(t) + "</p>";
    }).join("");
    $("#reader-counter").textContent = ch.seq + " / " + ch.totalChapters;
    var pct = Math.max(2, Math.round((ch.seq / ch.totalChapters) * 100));
    $("#reader-progress-bar").style.width = pct + "%";

    var prevBtn = $('.reader-tool[data-action="reader-prev"]');
    var nextBtn = $('.reader-tool[data-action="reader-next"]');
    prevBtn.disabled = !ch.prevChapterId;
    nextBtn.disabled = !ch.nextChapterId;

    state.lastNovelId = ch.novelId;
    state.lastReadNovelId = ch.novelId;
    state.progress[ch.novelId] = { seq: ch.seq, percent: pct };
    saveState();

    $("#reader-scroll").scrollTop = 0;
    applyReaderTheme();

    if (state.loggedIn) {
      GS.api.saveProgress(ch.novelId, { chapterId: ch.chapterId, percent: pct * 10 }).catch(function () {});
    }
  }

  function applyReaderTheme() {
    var screen = $("#reader-screen");
    screen.classList.remove("theme-paper", "theme-yellow", "theme-night");
    screen.classList.add("theme-" + state.theme);
    screen.style.setProperty("--reader-size", state.fontSize + "px");
    var mode = state.theme === "night" ? "night" : "paper";
    if (current === "reader") $("#phone-screen").setAttribute("data-mode", mode);
  }

  function changeFont(delta) {
    state.fontSize = Math.min(24, Math.max(14, state.fontSize + delta));
    saveState();
    applyReaderTheme();
    var v = $("#font-value");
    if (v) v.textContent = state.fontSize + "px";
  }

  /* ---------- shelf ---------- */
  function renderBookshelf() {
    var body = $("#shelf-body");
    if (!state.loggedIn) {
      body.innerHTML = '<div class="shelf-head"><span class="shelf-title">书架</span></div>' +
        '<div class="guest-hint">' + window.icon("lock", 16) +
        '<span>登录后，书架与阅读进度会自动同步。</span></div>' +
        '<div class="app-empty">' +
        '<div class="empty-mark">' + window.icon("bookmark", 26) + '</div>' +
        '<div class="app-empty-title">登录后拥有自己的书架</div>' +
        '<div class="app-empty-desc">收藏想读的故事，换一台设备也能接着上次的地方读。</div>' +
        '<button class="btn btn-gold" data-action="login-open">微信登录</button>' +
        '</div>';
      return;
    }
    if (!state.shelf.length) {
      body.innerHTML = '<div class="shelf-head"><span class="shelf-title">书架</span></div>' +
        '<div class="app-empty">' +
        '<div class="empty-mark">' + window.icon("book-open", 26) + '</div>' +
        '<div class="app-empty-title">书架还是空的</div>' +
        '<div class="app-empty-desc">去书库挑一本，睡前读两章。</div>' +
        '<button class="btn btn-gold" data-action="go-library">去书库看看</button>' +
        '</div>';
      return;
    }
    var manage = body.dataset.manage === "1";
    body.className = manage ? "shelf-manage-mode" : "";
    body.innerHTML = '<div class="shelf-head"><span class="shelf-title">书架</span>' +
      '<button class="shelf-manage ' + (manage ? "on" : "") + '" data-action="toggle-manage">' +
      (manage ? "完成" : "管理") + '</button></div>' +
      '<div class="shelf-list">' + state.shelf.map(function (id) {
        var n = DB.findNovel(id);
        if (!n) return "";
        var p = progressOf(id) || { seq: 1, percent: 0 };
        return '<div class="shelf-item" data-novel="' + n.id + '">' +
          coverHtml(n) +
          '<div class="shelf-main">' +
          '<div class="shelf-name">' + escapeHtml(n.title) + '</div>' +
          '<div class="shelf-author">' + escapeHtml(n.author) + ' · 第 ' + p.seq + ' / ' + n.chapterCount + ' 章</div>' +
          '<div class="shelf-progress"><div class="shelf-progress-label"><span>已读 ' + p.percent + '%</span><span>' +
          (p.percent >= 100 ? "已读完" : "继续阅读") + '</span></div>' +
          '<div class="shelf-bar"><span style="width:' + p.percent + '%"></span></div></div>' +
          '</div>' +
          '<button class="shelf-remove" data-action="remove-shelf" data-novel-id="' + n.id + '" aria-label="移出书架">' +
          window.icon("x", 12) + '</button>' +
          '</div>';
      }).join("") + '</div>';
  }

  /* ---------- mine ---------- */
  function renderMine() {
    var card = $("#mine-card");
    var logoutRow = $("#logout-row");
    if (state.loggedIn) {
      var name = state.member ? state.member.nickname : "纸飞机";
      var avatar = state.member ? state.member.avatarText : "纸";
      card.innerHTML = '<div class="mine-card">' +
        '<div class="mine-profile">' +
        '<div class="avatar">' + escapeHtml(avatar) + '</div>' +
        '<div><div class="mine-name">' + escapeHtml(name) + '</div>' +
        '<div class="mine-id">ID · m8 · 与微信同步</div></div>' +
        '</div>' +
        '<div class="mine-stats">' +
        '<div class="mine-stat"><b>3.2h</b><span>本周阅读</span></div>' +
        '<div class="mine-stat"><b>' + (state.shelf.length ? 4 : 0) + '</b><span>已读书</span></div>' +
        '<div class="mine-stat"><b>' + state.shelf.length + '</b><span>书架</span></div>' +
        '</div></div>';
      logoutRow.classList.remove("hidden");
    } else {
      card.innerHTML = '<div class="mine-card mine-guest">' +
        '<div class="mine-profile" data-action="login-open">' +
        '<div class="avatar">夜</div>' +
        '<div><div class="mine-name">点击登录</div>' +
        '<div class="mine-id">登录后同步书架与阅读进度</div></div>' +
        '</div>' +
        '<div class="mine-stats">' +
        '<div class="mine-stat"><b>--</b><span>本周阅读</span></div>' +
        '<div class="mine-stat"><b>--</b><span>已读书</span></div>' +
        '<div class="mine-stat"><b>--</b><span>书架</span></div>' +
        '</div></div>';
      logoutRow.classList.add("hidden");
    }
  }

  /* ---------- sheets ---------- */
  var sheet = $("#sheet");
  var sheetMask = $("#sheet-mask");

  function openSheetBase(title, sub, cls) {
    $("#sheet-title").textContent = title;
    $("#sheet-sub").textContent = sub || "";
    sheet.className = "sheet open" + (cls ? " " + cls : "");
    sheetMask.classList.add("open");
    sheet.setAttribute("aria-hidden", "false");
  }
  function closeSheet() {
    sheet.classList.remove("open");
    sheetMask.classList.remove("open");
    sheet.setAttribute("aria-hidden", "true");
    pendingShelfAdd = null;
  }

  function openCatalogSheet() {
    var novelId = currentChapter ? currentChapter.novelId : (currentNovel ? currentNovel.id : currentNovelId);
    if (!novelId) return;
    if (!catalogChapters.length) {
      toast("目录加载中，请稍候");
      return;
    }
    var activeSeq = 0;
    if (currentChapter && currentChapter.novelId === novelId) {
      activeSeq = currentChapter.seq;
    } else {
      var pr = progressOf(novelId);
      if (pr) activeSeq = pr.seq;
    }
    var title = (currentNovel && currentNovel.id === novelId) ? currentNovel.title :
      (currentChapter && currentChapter.novelId === novelId ? currentChapter.novelTitle : "目录");
    openSheetBase("目录", "共 " + catalogChapters.length + " 章 · " + title);
    var currentSeq = activeSeq;
    var html = '<div class="sheet-searchbar">' + window.icon("search", 15) +
      '<input id="catalog-filter" type="text" placeholder="搜索章节" autocomplete="off"></div>' +
      '<div class="chapter-grid" id="chapter-grid">' + catalogChapters.map(function (c) {
        return '<button class="chapter-item ' + (c.seq === currentSeq ? "active" : "") + '" data-chapter="' + c.seq + '">' +
          '<span class="no">' + String(c.seq).padStart(2, "0") + '</span>' +
          '<span class="nm">' + escapeHtml(c.title) + '</span></button>';
      }).join("") + '</div>';
    $("#sheet-body").innerHTML = html;
    var filter = $("#catalog-filter");
    if (filter) {
      filter.addEventListener("input", function () {
        var kw = this.value.trim();
        $$("#chapter-grid .chapter-item").forEach(function (el) {
          var txt = el.textContent;
          el.style.display = (!kw || txt.indexOf(kw) > -1) ? "" : "none";
        });
      });
    }
  }

  function openSettingsSheet() {
    openSheetBase("阅读设置", "设置会保存在本机");
    $("#sheet-body").innerHTML =
      '<div class="settings-row">' +
      '<div><div class="settings-label">正文字号</div><div class="settings-desc">14 – 24 px</div></div>' +
      '<div class="font-controls">' +
      '<button class="font-btn" data-action="font-dec">A−</button>' +
      '<span class="font-value" id="font-value">' + state.fontSize + 'px</span>' +
      '<button class="font-btn" data-action="font-inc">A+</button>' +
      '</div></div>' +
      '<div class="settings-row">' +
      '<div><div class="settings-label">阅读背景</div><div class="settings-desc">夜间建议使用深色</div></div>' +
      '<div class="theme-swatches">' +
      '<button class="swatch paper ' + (state.theme === "paper" ? "active" : "") + '" data-action="set-theme" data-theme="paper" aria-label="纸白"></button>' +
      '<button class="swatch yellow ' + (state.theme === "yellow" ? "active" : "") + '" data-action="set-theme" data-theme="yellow" aria-label="月黄"></button>' +
      '<button class="swatch night ' + (state.theme === "night" ? "active" : "") + '" data-action="set-theme" data-theme="night" aria-label="夜间"></button>' +
      '</div></div>' +
      '<div class="settings-toggle-row"><div><div class="settings-label">自动保存进度</div>' +
      '<div class="settings-desc">登录后跨设备同步</div></div>' +
      '<label class="switch"><input type="checkbox" checked disabled><span class="switch-track"></span></label></div>' +
      '<div class="settings-note">游客的阅读进度仅保存在本机；登录后会与书架一起同步到服务端。</div>';
  }

  function openLoginSheet(pendingId) {
    pendingShelfAdd = pendingId || null;
    openSheetBase("登录凌晨三点", "同步书架与阅读进度", "login-sheet");
    $("#sheet-body").innerHTML =
      '<div class="login-hero">' +
      '<div class="login-mark">三</div>' +
      '<div class="login-title">写给还醒着的人</div>' +
      '<div class="login-desc">登录后同步书架与阅读进度<br>换一台设备，也能接着上次的地方读</div>' +
      '</div>' +
      '<div class="login-actions">' +
      '<button class="wechat-btn" data-action="login-submit">' +
      window.icon("message-circle", 18) + '微信一键登录</button>' +
      '</div>' +
      '<label class="login-agreement"><input type="checkbox" id="login-agree">' +
      '<span>我已阅读并同意<span class="link-text">《用户协议》</span>与<span class="link-text">《隐私政策》</span></span></label>' +
      '<div class="login-foot">演示环境 · 不会真的唤起微信授权</div>';
  }

  function handleLogin() {
    var agree = $("#login-agree");
    if (!agree || !agree.checked) {
      toast("请先阅读并同意用户协议");
      return;
    }
    var btn = $(".wechat-btn");
    if (btn) {
      btn.disabled = true;
      btn.innerHTML = "正在登录…";
    }
    GS.api.wechatLogin("demo_code").then(function (res) {
      state.loggedIn = true;
      state.member = res.member;
      if (pendingShelfAdd) {
        if (!isInShelf(pendingShelfAdd)) state.shelf.push(pendingShelfAdd);
      }
      saveState();
      var added = pendingShelfAdd;
      pendingShelfAdd = null;
      closeSheet();
      toast(added ? "登录成功，已加入书架" : "登录成功，已同步阅读进度");
      if (current === "detail") renderDetail();
      if (current === "bookshelf") renderBookshelf();
      if (current === "mine") renderMine();
      if (current === "home") { renderHome(true); }
    }).catch(function (err) {
      toast(err.message || "登录失败，请重试");
      if (btn) {
        btn.disabled = false;
        btn.innerHTML = window.icon("message-circle", 18) + "微信一键登录";
      }
    });
  }

  /* ---------- shelf actions ---------- */
  function toggleShelf(novelId) {
    if (!state.loggedIn) {
      openLoginSheet(novelId);
      return;
    }
    if (isInShelf(novelId)) {
      state.shelf = state.shelf.filter(function (x) { return x !== novelId; });
      saveState();
      toast("已移出书架");
    } else {
      state.shelf.push(novelId);
      saveState();
      toast("已加入书架");
    }
    if (current === "detail") renderDetail();
    if (current === "bookshelf") renderBookshelf();
  }

  /* ---------- events ---------- */
  document.addEventListener("click", function (e) {
    var t = e.target;
    if (!t || !t.closest) return;

    var jump = t.closest("[data-jump]");
    if (jump) { handleJump(jump.getAttribute("data-jump")); return; }

    var tab = t.closest("[data-tab]");
    if (tab) { handleTab(tab.getAttribute("data-tab")); return; }

    var el = t.closest("[data-action]");
    if (el) {
      handleAction(el);
      return;
    }

    var novelEl = t.closest("[data-novel]");
    if (novelEl) {
      openDetail(novelEl.getAttribute("data-novel"));
      return;
    }

    var chapEl = t.closest("[data-chapter]");
    if (chapEl) {
      var seq = Number(chapEl.getAttribute("data-chapter"));
      closeSheet();
      openReader(currentNovel ? currentNovel.id : currentNovelId, seq);
    }
  });

  function handleAction(el) {
    var action = el.getAttribute("data-action");

    switch (action) {
      case "open-search":
        $("#search-input").value = "";
        go("search");
        renderSearchInitial();
        setTimeout(function () { $("#search-input").focus(); }, 60);
        break;
      case "back":
        back();
        break;
      case "go-library":
        renderLibrary();
        go("library");
        break;
      case "go-category":
        state.categoryId = el.getAttribute("data-cat");
        state.keyword = "";
        $("#library-search").value = "";
        renderLibrary();
        go("library");
        break;
      case "set-category":
        state.categoryId = el.getAttribute("data-cat");
        renderLibrary();
        break;
      case "clear-filter":
        state.categoryId = "all";
        state.keyword = "";
        renderLibrary();
        break;
      case "retry-home":
        renderHome(true);
        break;
      case "retry-library":
        renderLibrary();
        break;
      case "toggle-shelf":
        toggleShelf(el.getAttribute("data-novel-id"));
        break;
      case "start-reading":
        var sid = el.getAttribute("data-novel-id");
        var sp = progressOf(sid);
        openReader(sid, sp ? sp.seq : 1);
        break;
      case "open-catalog":
        catalogChapters = currentChapters.slice();
        openCatalogSheet();
        break;
      case "reader-catalog":
        var cid = currentChapter ? currentChapter.novelId : (currentNovelId || state.lastNovelId || "n1");
        GS.api.getChapters(cid).then(function (list) {
          catalogChapters = list;
          openCatalogSheet();
        });
        break;
      case "reader-back":
        if (historyStack.length >= 2 && historyStack[historyStack.length - 2] === "detail") {
          back();
        } else {
          openDetail(currentNovelId || state.lastNovelId || "n1");
        }
        break;
      case "reader-prev":
        if (currentChapter && currentChapter.prevChapterId) openReader(currentChapter.novelId, currentChapter.seq - 1);
        break;
      case "reader-next":
        if (currentChapter && currentChapter.nextChapterId) openReader(currentChapter.novelId, currentChapter.seq + 1);
        break;
      case "reader-settings":
        openSettingsSheet();
        break;
      case "font-dec":
        changeFont(-1);
        break;
      case "font-inc":
        changeFont(1);
        break;
      case "set-theme":
        state.theme = el.getAttribute("data-theme");
        saveState();
        applyReaderTheme();
        $$(".swatch").forEach(function (s) {
          s.classList.toggle("active", s.getAttribute("data-theme") === state.theme);
        });
        break;
      case "close-sheet":
        closeSheet();
        break;
      case "login-open":
        openLoginSheet(null);
        break;
      case "login-submit":
        handleLogin();
        break;
      case "toggle-manage":
        var body = $("#shelf-body");
        body.dataset.manage = body.dataset.manage === "1" ? "0" : "1";
        renderBookshelf();
        break;
      case "remove-shelf":
        var rid = el.getAttribute("data-novel-id");
        state.shelf = state.shelf.filter(function (x) { return x !== rid; });
        saveState();
        renderBookshelf();
        toast("已移出书架");
        break;
      case "logout":
        state.loggedIn = false;
        state.member = null;
        saveState();
        renderMine();
        toast("已退出登录");
        break;
      case "clear-cache":
        toast("缓存已清理（演示）");
        break;
      case "about":
        toast("凌晨三点 V1.0.0 · 深夜文学阅读");
        break;
      case "feedback":
        toast("意见反馈将在正式版接入");
        break;
      case "more":
        toast("更多功能将在后续版本开放");
        break;
      case "toggle-summary":
        var sum = $("#detail-summary");
        if (sum) {
          var clamped = sum.classList.toggle("clamp");
          el.textContent = clamped ? "展开简介" : "收起简介";
        }
        break;
      case "hot-search":
        var word = el.getAttribute("data-word");
        $("#search-input").value = word;
        doSearch(word);
        break;
      default:
        break;
    }
  }

  $("#sheet-mask").addEventListener("click", closeSheet);

  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") closeSheet();
  });

  /* ---------- inputs ---------- */
  $("#library-search").addEventListener("input", function () {
    var v = this.value.trim();
    clearTimeout(libraryTimer);
    libraryTimer = setTimeout(function () {
      state.keyword = v;
      renderLibrary();
    }, 300);
  });

  $("#search-input").addEventListener("input", function () {
    var v = this.value.trim();
    clearTimeout(searchTimer);
    searchTimer = setTimeout(function () { doSearch(v); }, 300);
  });

  $("#sort-toggle").addEventListener("click", function () {
    state.sort = state.sort === "latest" ? "hot" : "latest";
    this.innerHTML = (state.sort === "latest" ? "最新上架" : "按热度") + " " + window.icon("chevron-down", 13);
    renderLibrary();
  });

  $("#reset-demo").addEventListener("click", function () {
    try { localStorage.removeItem(STORAGE_KEY); } catch (e) { /* ignore */ }
    location.reload();
  });

  /* ---------- phone scaling ---------- */
  function scalePhone() {
    var w = window.innerWidth;
    var h = window.innerHeight;
    if (w <= 560) return;
    var side = w > 900 ? (w > 1080 ? 300 : 248) : 0;
    var availW = w - side - 72;
    var availH = h - 72;
    var zoom = Math.min(1, availW / 390, availH / 844);
    zoom = Math.max(0.58, zoom);
    document.documentElement.style.setProperty("--pzoom", zoom.toFixed(3));
  }

  /* ---------- init ---------- */
  function init() {
    loadState();
    hydrateIcons();
    scalePhone();
    window.addEventListener("resize", scalePhone);

    renderHome();
    renderMine();
    applyReaderTheme();
    $("#phone-screen").setAttribute("data-mode", "night");
  }

  init();
})();
