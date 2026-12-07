/* ============================================================
   Admin prototype logic — auth, views, novels, import wizard,
   chapters, categories, members.
   ============================================================ */
(function () {
  "use strict";

  var $ = function (sel, root) { return (root || document).querySelector(sel); };
  var $$ = function (sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); };

  var SESSION_KEY = "gs_admin_demo_v1";

  var state = {
    loggedIn: false,
    view: "dashboard",
    novels: { page: 1, size: 8, keyword: "", categoryId: "all", status: "all" },
    chaptersNovelId: "n1",
    membersKeyword: "",
    editing: null,
    editTags: [],
    imp: { step: 1, file: null, preview: null, parsing: false, progress: 0, result: null, timer: null },
    modalOk: null,
    memberTimer: null
  };

  var CRUMBS = {
    dashboard: "数据概览",
    novels: "小说管理",
    "novel-edit": "新建 / 编辑小说",
    import: "导入向导",
    chapters: "章节管理",
    categories: "分类管理",
    members: "成员列表"
  };

  /* ---------- helpers ---------- */
  function escapeHtml(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  }
  function hydrateIcons(root) {
    $$("[data-icon]", root || document).forEach(function (el) {
      el.innerHTML = window.icon(el.getAttribute("data-icon"), 20);
    });
  }
  function formatNum(n) {
    return Number(n || 0).toLocaleString("zh-CN");
  }
  function formatWords(n) {
    n = Number(n || 0);
    return n >= 10000 ? (n / 10000).toFixed(1) + " 万字" : n + " 字";
  }
  function statusBadge(status) {
    if (status === "PUBLISHED") return '<span class="badge badge-success">已发布</span>';
    if (status === "OFFLINE") return '<span class="badge badge-warning">已下线</span>';
    return '<span class="badge badge-neutral">草稿</span>';
  }
  function toast(msg, type) {
    var host = $("#toast-host");
    var el = document.createElement("div");
    el.className = "toast";
    el.innerHTML = window.icon(type === "error" ? "alert-triangle" : "check-circle", 15) +
      "<span>" + escapeHtml(msg) + "</span>";
    host.appendChild(el);
    setTimeout(function () {
      el.classList.add("out");
      setTimeout(function () { el.remove(); }, 220);
    }, 2400);
  }
  function adminCover(novel, cls) {
    var theme = novel.theme || "ink";
    return '<div class="cover ' + (cls || "") + ' theme-' + theme + '">' +
      '<div class="cv-moon"></div><div class="cv-rule"></div>' +
      '<div class="cv-title">' + escapeHtml(novel.title || "未命名") + '</div>' +
      '<div class="cv-author">' + escapeHtml(novel.author || "佚名") + '</div>' +
      '</div>';
  }

  /* ---------- auth ---------- */
  function showShell() {
    $("#login-screen").classList.add("hidden");
    $("#admin-shell").classList.add("visible");
    state.loggedIn = true;
  }
  function showLogin() {
    $("#login-screen").classList.remove("hidden");
    $("#admin-shell").classList.remove("visible");
    state.loggedIn = false;
  }
  function handleLogin(e) {
    e.preventDefault();
    var username = $("#login-username").value.trim();
    var password = $("#login-password").value;
    var errBox = $("#login-error");
    if (!username || !password) {
      $("#login-error-text").textContent = "请输入账号和密码";
      errBox.classList.add("show");
      return;
    }
    var btn = $("#login-submit");
    btn.disabled = true;
    btn.textContent = "正在登录…";
    errBox.classList.remove("show");
    GS.api.adminLogin(username, password).then(function () {
      sessionStorage.setItem(SESSION_KEY, "1");
      btn.disabled = false;
      btn.textContent = "登录";
      showShell();
      renderView("dashboard");
      toast("登录成功");
    }).catch(function (err) {
      btn.disabled = false;
      btn.textContent = "登录";
      $("#login-error-text").textContent = err.message || "账号或密码不正确";
      errBox.classList.add("show");
    });
  }
  function handleLogout() {
    sessionStorage.removeItem(SESSION_KEY);
    showLogin();
    $("#login-form").reset();
    $("#login-error").classList.remove("show");
    toast("已退出登录");
  }

  /* ---------- view routing ---------- */
  function renderView(view) {
    state.view = view;
    $$("#admin-nav button").forEach(function (b) {
      b.classList.toggle("active", b.getAttribute("data-view") === view);
    });
    $("#crumb").textContent = CRUMBS[view] || "";
    if (view !== "import" && state.imp.timer) {
      clearInterval(state.imp.timer);
      state.imp.timer = null;
    }
    if (view === "dashboard") renderDashboard();
    else if (view === "novels") renderNovels();
    else if (view === "import") renderImport();
    else if (view === "chapters") renderChapters();
    else if (view === "categories") renderCategories();
    else if (view === "members") renderMembers();
  }

  /* ---------- dashboard ---------- */
  function renderDashboard() {
    var main = $("#admin-main");
    main.innerHTML = '<div class="page-heading"><div><h1>数据概览</h1><p>正在读取今日数据…</p></div></div>' +
      '<div class="stat-grid">' + new Array(5).join('<div class="stat-card"><div class="skeleton" style="height:72px"></div></div>') + '</div>';
    GS.api.adminOverview().then(function (d) {
      var top = d.topNovels || [];
      var maxViews = Math.max.apply(null, top.map(function (n) { return n.views; }).concat([1]));
      var html = '<div class="page-heading">' +
        '<div><h1>数据概览</h1><p>2026 年 12 月 7 日 · 凌晨三点。今日有 1 条导入失败记录待处理。</p></div>' +
        '<div class="heading-actions">' +
        '<button class="btn btn-ghost" data-action="go-import">' + window.icon("upload-cloud", 16) + '导入小说</button>' +
        '<button class="btn btn-primary" data-action="new-novel">' + window.icon("plus", 16) + '新建小说</button>' +
        '</div></div>';

      html += '<div class="stat-grid">' +
        statCard("小说总数", d.novelTotal, "含草稿", "book-open", "+2 本周") +
        statCard("已发布", d.publishedTotal, "对读者可见", "check-circle", "正常") +
        statCard("章节总数", formatNum(d.chapterTotal), "全部作品", "list", "持续更新") +
        statCard("累计阅读", formatNum(d.viewTotal), "全部小说", "eye", "+12.6%") +
        '</div>';

      html += '<div class="dash-grid">' +
        '<div class="card"><div class="card-head"><div><div class="card-title">最近导入</div>' +
        '<div class="card-sub">同步执行 · 失败可重试</div></div>' +
        '<button class="btn btn-quiet btn-sm" data-action="go-import">去导入</button></div>' +
        (d.recentImports || []).map(function (it) {
          return '<div class="recent-row">' +
            '<div class="recent-icon">' + window.icon(it.status === "SUCCESS" ? "file-text" : "alert-triangle", 15) + '</div>' +
            '<div class="recent-main"><div class="recent-title">' + escapeHtml(it.novelTitle) + '</div>' +
            '<div class="recent-sub">' + escapeHtml(it.fileName) + ' · ' + it.chapters + ' 章 · ' + it.time + '</div></div>' +
            (it.status === "SUCCESS" ? '<span class="badge badge-success">成功</span>' : '<span class="badge badge-danger">失败</span>') +
            '</div>';
        }).join("") + '</div>' +

        '<div class="dash-stack">' +
        '<div class="card"><div class="card-head"><div class="card-title">热门小说</div>' +
        '<span class="tag tag-gold">按阅读量</span></div>' +
        top.map(function (n, i) {
          var w = Math.max(6, Math.round((n.views / maxViews) * 100));
          return '<div class="rank-bar-row"><div class="rank-bar-head"><span>' + (i + 1) + '. ' + escapeHtml(n.title) + '</span>' +
            '<span>' + formatNum(n.views) + '</span></div><div class="rank-bar"><i style="width:' + w + '%"></i></div></div>';
        }).join("") + '<div class="bar-note">阅读量为演示数据，真实环境由 Redis 定时落库。</div></div>' +

        '<div class="card"><div class="card-head"><div class="card-title">快捷操作</div></div>' +
        '<div class="quick-grid">' +
        '<button class="quick-btn" data-action="go-import">' + window.icon("upload-cloud", 18) +
        '<b>导入小说</b><span>TXT / MD 自动分章</span></button>' +
        '<button class="quick-btn" data-action="new-novel">' + window.icon("plus", 18) +
        '<b>新建小说</b><span>手动创建草稿</span></button>' +
        '<button class="quick-btn" data-action="go-chapters">' + window.icon("list", 18) +
        '<b>章节管理</b><span>校对与排序</span></button>' +
        '<button class="quick-btn" data-action="go-categories">' + window.icon("folder", 18) +
        '<b>分类管理</b><span>维护书库分类</span></button>' +
        '</div></div>' +
        '</div></div>';

      main.innerHTML = html;
    }).catch(function () {
      main.innerHTML = '<div class="card"><div class="empty"><span data-icon="alert-triangle"></span>' +
        '<div class="empty-title">数据加载失败</div><div class="empty-sub">请刷新页面重试</div></div></div>';
      hydrateIcons(main);
    });
  }

  function statCard(label, value, foot, iconName, trend) {
    return '<div class="stat-card">' +
      '<div class="stat-icon">' + window.icon(iconName, 16) + '</div>' +
      '<div class="stat-label">' + label + '</div>' +
      '<div class="stat-value">' + value + '</div>' +
      '<div class="stat-foot"><span class="up">' + window.icon("trending-up", 12) + trend + '</span>' +
      '<span>· ' + foot + '</span></div></div>';
  }

  /* ---------- novels list ---------- */
  function renderNovels() {
    var main = $("#admin-main");
    main.innerHTML = '<div class="page-heading"><div><h1>小说管理</h1><p>管理小说元信息、发布状态与章节。</p></div>' +
      '<div class="heading-actions"><button class="btn btn-ghost" data-action="go-import">' + window.icon("upload-cloud", 16) + '导入小说</button>' +
      '<button class="btn btn-primary" data-action="new-novel">' + window.icon("plus", 16) + '新建小说</button></div></div>' +
      '<div class="card"><div class="toolbar">' +
      '<input class="input" id="novel-search" placeholder="搜书名或作者" value="' + escapeHtml(state.novels.keyword) + '">' +
      '<select class="select" id="novel-category">' + categoryOptions(state.novels.categoryId, true) + '</select>' +
      '<select class="select" id="novel-status">' +
      '<option value="all"' + (state.novels.status === "all" ? " selected" : "") + '>全部状态</option>' +
      '<option value="PUBLISHED"' + (state.novels.status === "PUBLISHED" ? " selected" : "") + '>已发布</option>' +
      '<option value="DRAFT"' + (state.novels.status === "DRAFT" ? " selected" : "") + '>草稿</option>' +
      '<option value="OFFLINE"' + (state.novels.status === "OFFLINE" ? " selected" : "") + '>已下线</option>' +
      '</select>' +
      '<button class="btn btn-ghost btn-sm" data-action="apply-novel-filter">筛选</button>' +
      '<div class="toolbar-spacer"></div><span class="muted" id="novel-total">加载中…</span>' +
      '</div><div id="novel-table"><div class="table-empty"><div class="skeleton" style="height:160px"></div></div></div></div>';

    GS.api.adminListNovels(state.novels).then(function (res) {
      $("#novel-total").textContent = "共 " + res.total + " 本";
      var rows = res.records.map(function (n) {
        var canDelete = n.status === "DRAFT";
        var nextStatus = n.status === "PUBLISHED" ? "OFFLINE" : "PUBLISHED";
        return '<tr>' +
          '<td><div class="novel-cell">' + adminCover(n, "table-cover") +
          '<div><div class="novel-cell-title">' + escapeHtml(n.title) + '</div>' +
          '<div class="novel-cell-sub">' + escapeHtml(n.author) + '</div></div></div></td>' +
          '<td>' + escapeHtml(n.category) + '</td>' +
          '<td class="num">' + (n.chapterCount || 0) + '</td>' +
          '<td class="num">' + formatWords(n.wordCount) + '</td>' +
          '<td>' + statusBadge(n.status) + '</td>' +
          '<td class="num">' + formatNum(n.views) + '</td>' +
          '<td class="num">' + escapeHtml(n.updatedAt || "—") + '</td>' +
          '<td><div class="actions">' +
          '<button class="btn btn-quiet" data-action="edit-novel" data-id="' + n.id + '">编辑</button>' +
          '<button class="btn btn-quiet" data-action="manage-chapters" data-id="' + n.id + '">章节</button>' +
          '<button class="btn btn-quiet" data-action="toggle-status" data-id="' + n.id + '" data-status="' + nextStatus + '">' +
          (n.status === "PUBLISHED" ? "下线" : "发布") + '</button>' +
          (canDelete ? '<button class="btn btn-quiet" style="color:var(--danger)" data-action="delete-novel" data-id="' + n.id + '">删除</button>' : "") +
          '</div></td></tr>';
      }).join("");

      var tableHtml = '<div class="table-wrap"><table class="table"><thead><tr>' +
        '<th>小说</th><th>分类</th><th>章节</th><th>字数</th><th>状态</th><th>阅读</th><th>更新时间</th><th>操作</th>' +
        '</tr></thead><tbody>' + (rows || '<tr><td colspan="8"><div class="empty"><span data-icon="book-open"></span>' +
          '<div class="empty-title">还没有小说</div><div class="empty-sub">从导入向导开始，或手动新建一本。</div></div></td></tr>') +
        '</tbody></table></div>' +
        '<div class="pagination"><span>第 ' + res.page + ' / ' + res.pages + ' 页 · 每页 ' + res.size + ' 条</span>' +
        '<div class="pager">' +
        '<button data-action="novel-page" data-page="' + (res.page - 1) + '"' + (res.page <= 1 ? " disabled" : "") + '>上一页</button>' +
        '<button class="active" data-action="novel-page" data-page="' + res.page + '">' + res.page + '</button>' +
        '<button data-action="novel-page" data-page="' + (res.page + 1) + '"' + (res.page >= res.pages ? " disabled" : "") + '>下一页</button>' +
        '</div></div>';
      $("#novel-table").innerHTML = tableHtml;
      hydrateIcons($("#novel-table"));
    }).catch(function () {
      $("#novel-table").innerHTML = '<div class="empty"><span data-icon="alert-triangle"></span>' +
        '<div class="empty-title">列表加载失败</div><div class="empty-sub">请稍后重试</div></div>';
      hydrateIcons($("#novel-table"));
    });
  }

  function categoryOptions(selected, withAll) {
    var html = withAll ? '<option value="all"' + (selected === "all" ? " selected" : "") + '>全部分类</option>' : "";
    html += DB.categories.map(function (c) {
      return '<option value="' + c.id + '"' + (selected === c.id ? " selected" : "") + '>' + escapeHtml(c.name) + '</option>';
    }).join("");
    return html;
  }

  /* ---------- novel edit ---------- */
  function blankNovel() {
    return {
      id: null, title: "", author: "", categoryId: "c1", category: "悬疑",
      tags: [], summary: "", status: "DRAFT", theme: "ink",
      wordCount: 0, chapterCount: 0, views: 0
    };
  }

  function renderNovelEdit(id) {
    state.view = "novel-edit";
    $("#crumb").textContent = CRUMBS["novel-edit"];
    $$("#admin-nav button").forEach(function (b) {
      b.classList.toggle("active", b.getAttribute("data-view") === "novels");
    });
    var main = $("#admin-main");
    main.innerHTML = '<div class="page-heading"><div><h1>小说编辑</h1><p>正在加载…</p></div></div>' +
      '<div class="card"><div class="card-body"><div class="skeleton" style="height:220px"></div></div></div>';

    if (!id) {
      state.editing = blankNovel();
      state.editTags = [];
      renderEditForm();
      return;
    }
    GS.api.adminGetNovel(id).then(function (n) {
      state.editing = n;
      state.editTags = (n.tags || []).slice();
      renderEditForm();
    }).catch(function (err) {
      toast(err.message || "小说不存在", "error");
      renderView("novels");
    });
  }

  function renderEditForm() {
    var n = state.editing;
    var isNew = !n.id;
    var main = $("#admin-main");
    main.innerHTML = '<div class="page-heading">' +
      '<div><h1>' + (isNew ? "新建小说" : "编辑小说") + '</h1>' +
      '<p>' + (isNew ? "创建一本草稿，或直接使用导入向导批量导入。" : "修改会即时影响用户端展示。") + '</p></div>' +
      '<div class="heading-actions"><button class="btn btn-ghost" data-action="cancel-edit">返回列表</button>' +
      '<button class="btn btn-primary" data-action="save-novel">' + window.icon("check", 16) + '保存</button></div></div>' +
      '<div class="form-layout">' +
      '<div class="form-stack"><div class="card"><div class="card-head"><div class="card-title">基本信息</div>' +
      '<span class="tag">' + (isNew ? "新建" : "ID " + n.id) + '</span></div>' +
      '<div class="card-body form-card-body">' +
      '<div class="form-grid-2">' +
      '<div class="field"><label class="field-label" for="edit-title">书名<span class="req">*</span></label>' +
      '<input class="input" id="edit-title" maxlength="80" value="' + escapeHtml(n.title) + '" placeholder="例如：雾港来信"></div>' +
      '<div class="field"><label class="field-label" for="edit-author">作者<span class="req">*</span></label>' +
      '<input class="input" id="edit-author" maxlength="40" value="' + escapeHtml(n.author) + '" placeholder="例如：沈砚"></div>' +
      '</div>' +
      '<div class="form-grid-2">' +
      '<div class="field"><label class="field-label" for="edit-category">分类<span class="req">*</span></label>' +
      '<select class="select" id="edit-category">' + categoryOptions(n.categoryId, false) + '</select></div>' +
      '<div class="field"><label class="field-label" for="edit-status">状态</label>' +
      '<select class="select" id="edit-status">' +
      '<option value="DRAFT"' + (n.status === "DRAFT" ? " selected" : "") + '>草稿</option>' +
      '<option value="PUBLISHED"' + (n.status === "PUBLISHED" ? " selected" : "") + '>已发布</option>' +
      '<option value="OFFLINE"' + (n.status === "OFFLINE" ? " selected" : "") + '>已下线</option>' +
      '</select><span class="field-hint">发布需要至少 1 个章节</span></div>' +
      '</div>' +
      '<div class="field"><label class="field-label">标签</label>' +
      '<div class="tag-input" id="tag-chips-wrap">' +
      '<span id="tag-chips" style="display:contents"></span>' +
      '<input id="edit-tag-input" maxlength="10" placeholder="输入后回车添加，最多 5 个">' +
      '</div><span class="field-hint">例如：推理、海港、群像</span></div>' +
      '<div class="field"><label class="field-label" for="edit-summary">简介</label>' +
      '<textarea class="textarea" id="edit-summary" maxlength="1200" placeholder="一句话说清故事的开头">' + escapeHtml(n.summary) + '</textarea>' +
      '<span class="field-hint">' + (n.summary ? n.summary.length : 0) + ' / 1200</span></div>' +
      '</div></div>' +
      '<div class="form-actions"><button class="btn btn-ghost" data-action="cancel-edit">取消</button>' +
      '<button class="btn btn-primary" data-action="save-novel">保存</button></div>' +
      '</div>' +

      '<div class="form-stack">' +
      '<div class="card"><div class="card-head"><div class="card-title">封面</div></div>' +
      '<div class="card-body">' +
      '<div class="cover-preview" id="cover-preview">' + adminCover(n) + '</div>' +
      '<div class="cover-upload" id="cover-upload" data-action="upload-cover" style="margin-top:14px">' +
      window.icon("upload-cloud", 22) + '<span>点击上传封面</span>' +
      '<span style="font-size:10px;color:#a49b8c">JPG / PNG / WebP · ≤5MB</span></div>' +
      '</div></div>' +
      '<div class="card"><div class="card-head"><div class="card-title">数据</div></div>' +
      '<div class="card-body"><div class="import-side-row"><span>章节</span><b>' + (n.chapterCount || 0) + ' 章</b></div>' +
      '<div class="import-side-row"><span>字数</span><b>' + formatWords(n.wordCount) + '</b></div>' +
      '<div class="import-side-row"><span>阅读量</span><b>' + formatNum(n.views) + '</b></div>' +
      '<div class="import-side-row"><span>状态</span><b>' + statusBadge(n.status) + '</b></div>' +
      '</div></div>' +
      '</div></div>';
    renderTagChips();
  }

  function renderTagChips() {
    var wrap = $("#tag-chips");
    if (!wrap) return;
    wrap.innerHTML = state.editTags.map(function (t, i) {
      return '<span class="tag-chip">' + escapeHtml(t) +
        '<button data-action="remove-tag" data-index="' + i + '" aria-label="移除">×</button></span>';
    }).join("");
  }

  function addTag() {
    var input = $("#edit-tag-input");
    if (!input) return;
    var v = input.value.trim();
    if (!v) return;
    if (state.editTags.length >= 5) { toast("最多添加 5 个标签", "error"); return; }
    if (state.editTags.indexOf(v) > -1) { input.value = ""; return; }
    state.editTags.push(v);
    input.value = "";
    renderTagChips();
  }

  function saveNovel() {
    var title = $("#edit-title").value.trim();
    var author = $("#edit-author").value.trim();
    var categoryId = $("#edit-category").value;
    var status = $("#edit-status").value;
    var summary = $("#edit-summary").value.trim();
    if (!title) { toast("请填写书名", "error"); $("#edit-title").focus(); return; }
    if (!author) { toast("请填写作者", "error"); $("#edit-author").focus(); return; }
    if (!categoryId) { toast("请选择分类", "error"); return; }
    if (status === "PUBLISHED" && (!state.editing || !state.editing.chapterCount)) {
      toast("发布前请先导入或新增至少 1 个章节", "error");
      return;
    }

    GS.api.adminSaveNovel({
      id: state.editing ? state.editing.id : null,
      title: title,
      author: author,
      categoryId: categoryId,
      tags: state.editTags.slice(),
      summary: summary,
      status: status
    }).then(function () {
      toast("已保存");
      renderView("novels");
    }).catch(function (err) {
      toast(err.message || "保存失败", "error");
    });
  }

  /* ---------- import wizard ---------- */
  function renderImport() {
    var imp = state.imp;
    var main = $("#admin-main");
    var step = imp.step;
    var stepper = '<div class="stepper">' +
      stepItem(1, "上传文件", step) + '<div class="step-line"></div>' +
      stepItem(2, "解析预览", step) + '<div class="step-line"></div>' +
      stepItem(3, "确认入库", step) + '</div>';

    var body = "";
    if (step === 1) {
      body = '<div class="import-body">' +
        '<div class="dropzone" id="dropzone">' + window.icon("upload-cloud", 34) +
        '<div class="dropzone-title">拖拽文件到这里，或点击选择</div>' +
        '<div class="dropzone-desc">支持 .txt / .md / .markdown，单个文件不超过 20MB<br>' +
        '服务端会自动识别 UTF-8 / GB18030 编码并按章节切分</div></div>' +
        '<input type="file" id="import-file" accept=".txt,.md,.markdown" hidden>' +
        (imp.file ? '<div class="file-row">' + window.icon("file-text", 20) +
          '<div class="flex-grow" style="flex:1"><div class="file-name">' + escapeHtml(imp.file.name) + '</div>' +
          '<div class="file-meta">' + (imp.file.size / 1024 / 1024).toFixed(2) + ' MB · 等待解析</div></div>' +
          '<span class="badge badge-info">已选择</span></div>' : "") +
        (imp.parsing ? '<div class="parse-progress"><div class="parse-progress-head">' +
          '<span>正在识别编码并切分章节…</span><span id="parse-pct">' + imp.progress + '%</span></div>' +
          '<div class="progress-track"><i id="parse-bar" style="width:' + imp.progress + '%"></i></div></div>' : "") +
        '<div class="import-actions"><button class="btn btn-ghost" data-action="cancel-import">取消</button>' +
        '<button class="btn btn-primary" data-action="parse-file"' + (imp.parsing ? " disabled" : "") + '>' +
        (imp.parsing ? "解析中…" : "开始解析") + '</button></div></div>';
    } else if (step === 2) {
      var p = imp.preview;
      var rows = p.chapters.map(function (c) {
        return '<tr data-temp-id="' + c.tempId + '">' +
          '<td class="num">' + String(c.seq).padStart(2, "0") + '</td>' +
          '<td><input class="chapter-title-input" value="' + escapeHtml(c.title) + '"></td>' +
          '<td class="num">' + formatNum(c.wordCount) + '</td>' +
          '<td class="chapter-content-preview">' + escapeHtml(c.preview) + '</td>' +
          '<td><label class="checkbox"><input type="checkbox"' + (c.included ? " checked" : "") + '></label></td>' +
          '</tr>';
      }).join("");
      body = '<div class="import-body">' +
        '<div class="summary-grid">' +
        '<div class="summary-item"><div class="summary-label">文件名</div><div class="summary-value" style="font-size:11px">' + escapeHtml(p.fileName) + '</div></div>' +
        '<div class="summary-item"><div class="summary-label">编码</div><div class="summary-value">' + escapeHtml(p.encoding) + '</div></div>' +
        '<div class="summary-item"><div class="summary-label">总字数</div><div class="summary-value">' + formatNum(p.totalChars) + '</div></div>' +
        '<div class="summary-item"><div class="summary-label">识别章节</div><div class="summary-value">' + p.chapterCount + ' 章</div></div>' +
        '<div class="summary-item"><div class="summary-label">平均每章</div><div class="summary-value">' + formatNum(p.avgChapterChars) + '</div></div>' +
        '</div>' +
        (p.warnings && p.warnings.length ? '<div class="warn-box">' + window.icon("alert-triangle", 16) +
          '<div>' + p.warnings.map(function (w) { return "· " + escapeHtml(w); }).join("<br>") + '</div></div>' : "") +
        '<div class="import-chapter-table"><table class="table"><thead><tr>' +
        '<th style="width:52px">序号</th><th style="width:220px">章节标题（可编辑）</th><th style="width:80px">字数</th>' +
        '<th>首段预览</th><th style="width:56px">导入</th></tr></thead><tbody id="import-chapters">' + rows + '</tbody></table></div>' +
        '<div class="import-actions"><button class="btn btn-ghost" data-action="import-back">上一步</button>' +
        '<button class="btn btn-primary" data-action="import-next">下一步</button></div></div>';
    } else if (step === 3) {
      var pv = imp.preview;
      var included = pv.chapters.filter(function (c) { return c.included; });
      var totalWords = included.reduce(function (s, c) { return s + c.wordCount; }, 0);
      var defaultTitle = pv.fileName.replace(/\.(txt|md|markdown)$/i, "").replace(/[-_].*全本$/, "");
      body = '<div class="import-body"><div class="import-confirm-grid">' +
        '<div class="card"><div class="card-head"><div class="card-title">小说信息</div></div>' +
        '<div class="card-body form-card-body">' +
        '<div class="form-grid-2"><div class="field"><label class="field-label" for="imp-title">书名<span class="req">*</span></label>' +
        '<input class="input" id="imp-title" value="' + escapeHtml(defaultTitle) + '" maxlength="80"></div>' +
        '<div class="field"><label class="field-label" for="imp-author">作者<span class="req">*</span></label>' +
        '<input class="input" id="imp-author" value="沈砚" maxlength="40"></div></div>' +
        '<div class="field"><label class="field-label" for="imp-category">分类</label>' +
        '<select class="select" id="imp-category">' + categoryOptions("c1", false) + '</select></div>' +
        '<div class="field"><label class="field-label" for="imp-summary">简介</label>' +
        '<textarea class="textarea" id="imp-summary" maxlength="1200">由文件《' + escapeHtml(pv.fileName) + '》导入，共 ' +
        included.length + ' 章。</textarea></div>' +
        '<label class="switch" style="margin-top:2px"><input type="checkbox" id="imp-publish" checked>' +
        '<span class="switch-track"></span><span>导入后立即发布（关闭则保存为草稿）</span></label>' +
        '</div></div>' +
        '<div class="import-side"><h4>入库摘要</h4>' +
        '<div class="import-side-row"><span>文件</span><b style="font-size:11px">' + escapeHtml(pv.fileName) + '</b></div>' +
        '<div class="import-side-row"><span>导入章节</span><b>' + included.length + ' 章</b></div>' +
        '<div class="import-side-row"><span>合计字数</span><b>' + formatNum(totalWords) + '</b></div>' +
        '<div class="import-side-row"><span>编码</span><b>' + escapeHtml(pv.encoding) + '</b></div>' +
        '<div class="import-side-row"><span>预计状态</span><b>以发布开关为准</b></div>' +
        '<div class="warn-box" style="margin:14px 0 0">' + window.icon("alert-triangle", 16) +
        '<div>确认后将在同一事务内写入小说、章节与正文，失败会整体回滚。</div></div>' +
        '</div></div>' +
        '<div class="import-actions"><button class="btn btn-ghost" data-action="import-back">上一步</button>' +
        '<button class="btn btn-primary" data-action="confirm-import">确认入库</button></div></div>';
    } else {
      var r = imp.result || {};
      body = '<div class="import-body"><div class="success-panel">' +
        '<div class="success-mark">' + window.icon("check-circle", 30) + '</div>' +
        '<div class="success-title">导入完成</div>' +
        '<div class="success-desc">已写入 ' + (r.chapterCount || 0) + ' 章、' + formatNum(r.wordCount || 0) +
        ' 字，当前状态：' + statusBadge(r.status || "DRAFT") + '。<br>用户端已可搜索到这本小说。</div>' +
        '<div class="success-actions"><button class="btn btn-ghost" data-action="import-another">继续导入</button>' +
        '<button class="btn btn-primary" data-action="view-imported" data-id="' + (r.novelId || "") + '">查看小说</button></div>' +
        '</div></div>';
    }

    main.innerHTML = '<div class="page-heading"><div><h1>导入向导</h1><p>上传小说文件，自动识别编码并分章，校对后入库。</p></div>' +
      '<div class="heading-actions"><button class="btn btn-ghost" data-action="new-novel">' + window.icon("plus", 16) + '手动新建</button></div></div>' +
      '<div class="card">' + stepper + body + '</div>';

    bindImportDropzone();
  }

  function stepItem(no, label, current) {
    var cls = current === no ? "step active" : (current > no ? "step done" : "step");
    return '<div class="' + cls + '"><div class="step-no">' + (current > no ? "✓" : no) + '</div>' +
      '<div class="step-label">' + label + '</div></div>';
  }

  function bindImportDropzone() {
    var dz = $("#dropzone");
    var fi = $("#import-file");
    if (!dz || !fi) return;
    dz.addEventListener("click", function () { fi.click(); });
    fi.addEventListener("change", function () {
      if (fi.files && fi.files[0]) {
        state.imp.file = fi.files[0];
        renderImport();
      }
    });
    ["dragover", "dragenter"].forEach(function (ev) {
      dz.addEventListener(ev, function (e) { e.preventDefault(); dz.classList.add("dragover"); });
    });
    ["dragleave", "drop"].forEach(function (ev) {
      dz.addEventListener(ev, function (e) { e.preventDefault(); dz.classList.remove("dragover"); });
    });
    dz.addEventListener("drop", function (e) {
      if (e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0]) {
        state.imp.file = e.dataTransfer.files[0];
        renderImport();
      }
    });
  }

  function updateParseProgress() {
    var bar = $("#parse-bar");
    var pct = $("#parse-pct");
    if (bar) bar.style.width = state.imp.progress + "%";
    if (pct) pct.textContent = state.imp.progress + "%";
  }

  function startParse() {
    var f = state.imp.file;
    if (!f) { toast("请先选择文件", "error"); return; }
    if (!/\.(txt|md|markdown)$/i.test(f.name)) { toast("仅支持 TXT / MD / MARKDOWN", "error"); return; }
    if (f.size > 20 * 1024 * 1024) { toast("文件不能超过 20MB", "error"); return; }
    state.imp.parsing = true;
    state.imp.progress = 4;
    renderImport();
    state.imp.timer = setInterval(function () {
      if (state.imp.progress < 92) {
        state.imp.progress = Math.min(92, state.imp.progress + Math.ceil(Math.random() * 7));
        updateParseProgress();
      }
    }, 110);
    GS.api.adminPreviewImport(f.name).then(function (p) {
      clearInterval(state.imp.timer);
      state.imp.timer = null;
      state.imp.parsing = false;
      state.imp.progress = 100;
      state.imp.preview = p;
      state.imp.step = 2;
      renderImport();
      toast("解析完成，识别 " + p.chapterCount + " 章");
    }).catch(function (err) {
      clearInterval(state.imp.timer);
      state.imp.timer = null;
      state.imp.parsing = false;
      renderImport();
      toast(err.message || "解析失败", "error");
    });
  }

  function collectImportEdits() {
    if (!state.imp.preview) return;
    $$("#import-chapters tr[data-temp-id]").forEach(function (tr) {
      var id = tr.getAttribute("data-temp-id");
      var c = state.imp.preview.chapters.find(function (x) { return x.tempId === id; });
      if (!c) return;
      var input = tr.querySelector(".chapter-title-input");
      var check = tr.querySelector('input[type="checkbox"]');
      c.title = input && input.value.trim() ? input.value.trim() : c.title;
      c.included = check ? check.checked : true;
    });
  }

  function confirmImport() {
    var title = $("#imp-title").value.trim();
    var author = $("#imp-author").value.trim();
    var categoryId = $("#imp-category").value;
    var summary = $("#imp-summary").value.trim();
    var publish = $("#imp-publish").checked;
    if (!title) { toast("请填写书名", "error"); return; }
    if (!author) { toast("请填写作者", "error"); return; }
    var included = state.imp.preview.chapters.filter(function (c) { return c.included; });
    if (!included.length) { toast("至少保留 1 个章节", "error"); return; }

    var btn = $('[data-action="confirm-import"]');
    if (btn) { btn.disabled = true; btn.textContent = "正在入库…"; }

    GS.api.adminConfirmImport({
      meta: { title: title, author: author, categoryId: categoryId, tags: ["导入"], summary: summary },
      chapters: state.imp.preview.chapters,
      publish: publish
    }).then(function (res) {
      state.imp.result = res;
      state.imp.step = 4;
      renderImport();
      toast("导入完成");
    }).catch(function (err) {
      if (btn) { btn.disabled = false; btn.textContent = "确认入库"; }
      toast(err.message || "导入失败", "error");
    });
  }

  function resetImport() {
    if (state.imp.timer) clearInterval(state.imp.timer);
    state.imp = { step: 1, file: null, preview: null, parsing: false, progress: 0, result: null, timer: null };
    renderImport();
  }

  /* ---------- chapters ---------- */
  function renderChapters() {
    var main = $("#admin-main");
    var all = DB.allNovels.slice();
    if (!all.length) {
      main.innerHTML = '<div class="page-heading"><div><h1>章节管理</h1><p>还没有小说。</p></div></div>';
      return;
    }
    var exists = all.some(function (n) { return n.id === state.chaptersNovelId; });
    if (!exists) state.chaptersNovelId = all[0].id;

    main.innerHTML = '<div class="page-heading"><div><h1>章节管理</h1><p>编辑标题与正文、调整顺序。排序通过相邻交换实现。</p></div>' +
      '<div class="heading-actions"><button class="btn btn-primary" data-action="add-chapter">' + window.icon("plus", 16) + '新增章节</button></div></div>' +
      '<div class="card"><div class="chapter-toolbar">' +
      '<select class="select" id="chapter-novel-select">' + all.map(function (n) {
        return '<option value="' + n.id + '"' + (n.id === state.chaptersNovelId ? " selected" : "") + '>' +
          escapeHtml(n.title) + ' · ' + n.status + '</option>';
      }).join("") + '</select>' +
      '<span class="muted" id="chapter-count">加载中…</span>' +
      '<div class="toolbar-spacer"></div><button class="btn btn-ghost btn-sm" data-action="go-import">从文件导入</button>' +
      '</div><div id="chapter-table"><div class="table-empty"><div class="skeleton" style="height:140px"></div></div></div></div>';

    var novel = DB.findNovel(state.chaptersNovelId);
    GS.api.adminChapters(state.chaptersNovelId).then(function (list) {
      $("#chapter-count").textContent = (novel ? novel.title : "") + " · 共 " + list.length + " 章";
      if (!list.length) {
        $("#chapter-table").innerHTML = '<div class="empty">' + window.icon("list", 34) +
          '<div class="empty-title">还没有章节</div><div class="empty-sub">从导入向导上传文件，或手动新增一章。</div>' +
          '<button class="btn btn-primary btn-sm" data-action="add-chapter">新增章节</button></div>';
        hydrateIcons($("#chapter-table"));
        return;
      }
      var rows = list.map(function (c, i) {
        return '<tr><td class="num">' + String(c.seq).padStart(2, "0") + '</td>' +
          '<td>' + escapeHtml(c.title) + '</td>' +
          '<td class="num">' + formatNum(c.wordCount) + '</td>' +
          '<td>' + statusBadge("PUBLISHED") + '</td>' +
          '<td class="num">' + escapeHtml(novel ? novel.updatedAt : "—") + '</td>' +
          '<td><div class="actions">' +
          '<div class="chapter-move">' +
          '<button data-action="move-chapter" data-id="' + c.id + '" data-dir="up"' + (i === 0 ? " disabled" : "") + '>' +
          window.icon("chevron-up", 10) + '</button>' +
          '<button data-action="move-chapter" data-id="' + c.id + '" data-dir="down"' + (i === list.length - 1 ? " disabled" : "") + '>' +
          window.icon("chevron-down", 10) + '</button>' +
          '</div>' +
          '<button class="btn btn-quiet" data-action="edit-chapter" data-id="' + c.id + '">编辑</button>' +
          '<button class="btn btn-quiet" style="color:var(--danger)" data-action="delete-chapter" data-id="' + c.id + '">删除</button>' +
          '</div></td></tr>';
      }).join("");
      $("#chapter-table").innerHTML = '<div class="table-wrap"><table class="table"><thead><tr>' +
        '<th style="width:64px">序号</th><th>标题</th><th style="width:100px">字数</th><th style="width:110px">状态</th>' +
        '<th style="width:150px">更新时间</th><th style="width:190px">操作</th></tr></thead><tbody>' + rows + '</tbody></table></div>';
      hydrateIcons($("#chapter-table"));
    }).catch(function () {
      $("#chapter-table").innerHTML = '<div class="empty">' + window.icon("alert-triangle", 34) +
        '<div class="empty-title">章节加载失败</div><div class="empty-sub">请稍后重试</div></div>';
      hydrateIcons($("#chapter-table"));
    });
  }

  function findChapter(chapterId) {
    var n = DB.findNovel(state.chaptersNovelId);
    if (!n) return null;
    return (n.chapters || []).find(function (c) { return c.id === chapterId; }) || null;
  }

  function openChapterEditor(chapterId) {
    var novel = DB.findNovel(state.chaptersNovelId);
    if (!novel) return;
    var chapter = chapterId ? findChapter(chapterId) : null;
    var isNew = !chapter;
    var content = isNew ? "" : (chapter._content || DB.chapterContent(novel.id, chapter.seq));
    $("#drawer-title").textContent = isNew ? "新增章节" : "编辑章节";
    $("#drawer-sub").textContent = novel.title + " · " + (isNew ? "新章节" : "第 " + chapter.seq + " 章");
    $("#drawer-body").innerHTML =
      '<div class="field"><label class="field-label" for="chapter-title">章节标题<span class="req">*</span></label>' +
      '<input class="input" id="chapter-title" maxlength="120" value="' + escapeHtml(isNew ? "" : chapter.title) + '"></div>' +
      '<div class="field"><label class="field-label" for="chapter-content">正文</label>' +
      '<textarea class="textarea drawer-textarea" id="chapter-content">' + escapeHtml(content) + '</textarea>' +
      '<span class="field-hint">纯文本，段落以空行分隔；一期不支持富文本。</span></div>';
    $("#drawer-foot").innerHTML = '<button class="btn btn-ghost" id="drawer-cancel">取消</button>' +
      '<button class="btn btn-primary" data-action="save-chapter" data-id="' + (isNew ? "" : chapter.id) + '">保存章节</button>';
    $("#drawer").classList.add("open");
    $("#drawer-mask").classList.add("open");
  }

  function closeDrawer() {
    $("#drawer").classList.remove("open");
    $("#drawer-mask").classList.remove("open");
  }

  function saveChapter(chapterId) {
    var title = $("#chapter-title").value.trim();
    var content = $("#chapter-content").value;
    if (!title) { toast("请填写章节标题", "error"); return; }
    GS.api.adminSaveChapter(state.chaptersNovelId, {
      id: chapterId || null, title: title, content: content
    }).then(function () {
      closeDrawer();
      renderChapters();
      toast(chapterId ? "章节已保存" : "章节已新增");
    }).catch(function (err) {
      toast(err.message || "保存失败", "error");
    });
  }

  /* ---------- categories ---------- */
  function renderCategories() {
    var main = $("#admin-main");
    main.innerHTML = '<div class="page-heading"><div><h1>分类管理</h1><p>分类用于用户端筛选；有小说关联的分类不可删除。</p></div></div>' +
      '<div class="card"><div class="category-add">' +
      '<input class="input" id="cat-name" maxlength="20" placeholder="新分类名称">' +
      '<input class="input num" id="cat-sort" type="number" placeholder="排序">' +
      '<button class="btn btn-primary" data-action="add-category">' + window.icon("plus", 16) + '添加分类</button>' +
      '</div><div id="category-table"><div class="table-empty"><div class="skeleton" style="height:160px"></div></div></div></div>';

    GS.api.adminCategories().then(function (list) {
      var rows = list.map(function (c) {
        return '<tr><td>' + escapeHtml(c.name) + '</td>' +
          '<td class="num">' + c.sort + '</td>' +
          '<td class="num">' + c.count + ' 本</td>' +
          '<td>' + (c.count > 0 ? '<span class="badge badge-success">使用中</span>' : '<span class="badge badge-neutral">空分类</span>') + '</td>' +
          '<td><div class="actions">' +
          '<button class="btn btn-quiet" style="color:var(--danger)" data-action="delete-category" data-id="' + c.id + '">删除</button>' +
          '</div></td></tr>';
      }).join("");
      $("#category-table").innerHTML = '<div class="table-wrap"><table class="table"><thead><tr>' +
        '<th>名称</th><th style="width:90px">排序</th><th style="width:90px">小说数</th><th style="width:120px">状态</th><th style="width:100px">操作</th>' +
        '</tr></thead><tbody>' + rows + '</tbody></table></div>';
    });
  }

  function addCategory() {
    var name = $("#cat-name").value.trim();
    var sort = Number($("#cat-sort").value) || (DB.categories.length + 1);
    if (!name) { toast("请填写分类名称", "error"); return; }
    GS.api.adminSaveCategory(name, sort).then(function () {
      toast("分类已添加");
      renderCategories();
    }).catch(function (err) {
      toast(err.message || "添加失败", "error");
    });
  }

  /* ---------- members ---------- */
  function renderMembers() {
    var main = $("#admin-main");
    main.innerHTML = '<div class="page-heading"><div><h1>成员列表</h1><p>一期只读，展示微信登录用户与阅读概况。</p></div></div>' +
      '<div class="card"><div class="toolbar">' +
      '<input class="input" id="member-search" placeholder="搜昵称或 OpenID" value="' + escapeHtml(state.membersKeyword) + '">' +
      '<button class="btn btn-ghost btn-sm" data-action="apply-member-filter">搜索</button>' +
      '<div class="toolbar-spacer"></div><span class="muted" id="member-total">加载中…</span>' +
      '</div><div id="member-table"><div class="table-empty"><div class="skeleton" style="height:160px"></div></div></div></div>';

    GS.api.adminMembers(state.membersKeyword).then(function (list) {
      $("#member-total").textContent = "共 " + list.length + " 位成员";
      var rows = list.map(function (m) {
        return '<tr><td><div class="member-cell"><div class="member-avatar">' + escapeHtml(m.nickname.slice(0, 1)) + '</div>' +
          '<span>' + escapeHtml(m.nickname) + '</span></div></td>' +
          '<td><span class="mono-mask">' + escapeHtml(m.openid) + '</span></td>' +
          '<td class="num">' + m.shelf + '</td>' +
          '<td class="num">' + m.readHours.toFixed(1) + ' h</td>' +
          '<td class="num">' + escapeHtml(m.joinedAt) + '</td>' +
          '<td><span class="badge badge-success">正常</span></td></tr>';
      }).join("");
      $("#member-table").innerHTML = '<div class="table-wrap"><table class="table"><thead><tr>' +
        '<th>昵称</th><th>OpenID</th><th style="width:90px">书架</th><th style="width:110px">累计阅读</th>' +
        '<th style="width:120px">注册时间</th><th style="width:90px">状态</th></tr></thead><tbody>' +
        (rows || '<tr><td colspan="6"><div class="empty">' + window.icon("users", 34) +
          '<div class="empty-title">没有匹配的成员</div></div></td></tr>') + '</tbody></table></div>';
      hydrateIcons($("#member-table"));
    }).catch(function () {
      $("#member-table").innerHTML = '<div class="empty">' + window.icon("alert-triangle", 34) +
        '<div class="empty-title">成员加载失败</div></div>';
      hydrateIcons($("#member-table"));
    });
  }

  /* ---------- modal ---------- */
  function openModal(title, bodyHtml, footHtml) {
    $("#modal-title").textContent = title;
    $("#modal-body").innerHTML = bodyHtml;
    $("#modal-foot").innerHTML = footHtml;
    $("#modal-mask").classList.add("open");
  }
  function closeModal() {
    $("#modal-mask").classList.remove("open");
    state.modalOk = null;
  }
  function confirmDialog(title, message, okLabel, onOk) {
    state.modalOk = onOk;
    openModal(title, '<p style="margin:0;font-size:13px;line-height:1.9;color:var(--admin-sub)">' + escapeHtml(message) + '</p>',
      '<button class="btn btn-ghost" id="modal-cancel">取消</button>' +
      '<button class="btn btn-danger" id="modal-ok">' + escapeHtml(okLabel) + '</button>');
  }

  /* ---------- action handling ---------- */
  function handleAction(el) {
    var action = el.getAttribute("data-action");
    var id = el.getAttribute("data-id");

    switch (action) {
      case "go-import":
        renderView("import");
        break;
      case "new-novel":
        renderNovelEdit(null);
        break;
      case "edit-novel":
        renderNovelEdit(id);
        break;
      case "cancel-edit":
        renderView("novels");
        break;
      case "save-novel":
        saveNovel();
        break;
      case "upload-cover":
        var up = $("#cover-upload");
        if (up) up.innerHTML = window.icon("check-circle", 20) + '<span>cover.jpg 已上传（演示）</span>' +
          '<span style="font-size:10px;color:#a49b8c">保存后生效</span>';
        toast("封面已上传（演示）");
        break;
      case "remove-tag":
        state.editTags.splice(Number(el.getAttribute("data-index")), 1);
        renderTagChips();
        break;
      case "apply-novel-filter":
        state.novels.keyword = $("#novel-search").value.trim();
        state.novels.page = 1;
        renderNovels();
        break;
      case "novel-page":
        state.novels.page = Math.max(1, Number(el.getAttribute("data-page")));
        renderNovels();
        break;
      case "toggle-status":
        var status = el.getAttribute("data-status");
        GS.api.adminSetStatus(id, status).then(function () {
          toast(status === "PUBLISHED" ? "已发布，用户端可见" : "已下线，用户端不可见");
          renderNovels();
        }).catch(function (err) {
          toast(err.message || "操作失败", "error");
        });
        break;
      case "delete-novel":
        confirmDialog("删除草稿", "删除后无法恢复，章节与正文会一并删除。确定继续吗？", "删除", function () {
          GS.api.adminDeleteNovel(id).then(function () {
            toast("草稿已删除");
            renderNovels();
          }).catch(function (err) {
            toast(err.message || "删除失败", "error");
          });
        });
        break;
      case "manage-chapters":
        state.chaptersNovelId = id;
        renderView("chapters");
        break;
      case "go-chapters":
        renderView("chapters");
        break;
      case "go-categories":
        renderView("categories");
        break;
      case "parse-file":
        startParse();
        break;
      case "cancel-import":
        resetImport();
        break;
      case "import-back":
        state.imp.step = Math.max(1, state.imp.step - 1);
        renderImport();
        break;
      case "import-next":
        collectImportEdits();
        state.imp.step = 3;
        renderImport();
        break;
      case "confirm-import":
        confirmImport();
        break;
      case "import-another":
        resetImport();
        break;
      case "view-imported":
        renderNovelEdit(id);
        break;
      case "add-chapter":
        openChapterEditor(null);
        break;
      case "edit-chapter":
        openChapterEditor(id);
        break;
      case "save-chapter":
        saveChapter(el.getAttribute("data-id"));
        break;
      case "delete-chapter":
        confirmDialog("删除章节", "删除后该章节将从目录中移除，序号会自动重排。确定继续吗？", "删除", function () {
          GS.api.adminDeleteChapter(state.chaptersNovelId, id).then(function () {
            toast("章节已删除");
            renderChapters();
          }).catch(function (err) {
            toast(err.message || "删除失败", "error");
          });
        });
        break;
      case "move-chapter":
        GS.api.adminMoveChapter(state.chaptersNovelId, id, el.getAttribute("data-dir")).then(function () {
          renderChapters();
        }).catch(function (err) {
          toast(err.message || "无法移动", "error");
        });
        break;
      case "add-category":
        addCategory();
        break;
      case "delete-category":
        confirmDialog("删除分类", "仅空分类可以删除，确定继续吗？", "删除", function () {
          GS.api.adminDeleteCategory(id).then(function () {
            toast("分类已删除");
            renderCategories();
          }).catch(function (err) {
            toast(err.message || "删除失败", "error");
          });
        });
        break;
      case "apply-member-filter":
        state.membersKeyword = $("#member-search").value.trim();
        renderMembers();
        break;
      default:
        break;
    }
  }

  /* ---------- global events ---------- */
  document.addEventListener("click", function (e) {
    var t = e.target;
    if (!t || !t.closest) return;

    if (t.closest("#modal-close") || t.closest("#modal-cancel")) { closeModal(); return; }
    if (t.closest("#modal-ok")) {
      var fn = state.modalOk;
      closeModal();
      if (fn) fn();
      return;
    }
    if (t.closest("#drawer-close") || t.closest("#drawer-cancel")) { closeDrawer(); return; }

    var nav = t.closest("[data-view]");
    if (nav) { renderView(nav.getAttribute("data-view")); return; }

    var el = t.closest("[data-action]");
    if (el) {
      handleAction(el);
      return;
    }
  });

  $("#modal-mask").addEventListener("click", function (e) {
    if (e.target === this) closeModal();
  });
  $("#drawer-mask").addEventListener("click", closeDrawer);

  document.addEventListener("change", function (e) {
    var t = e.target;
    if (t.id === "novel-category") {
      state.novels.categoryId = t.value;
      state.novels.page = 1;
      renderNovels();
    } else if (t.id === "novel-status") {
      state.novels.status = t.value;
      state.novels.page = 1;
      renderNovels();
    } else if (t.id === "chapter-novel-select") {
      state.chaptersNovelId = t.value;
      renderChapters();
    }
  });

  document.addEventListener("keydown", function (e) {
    if (e.key !== "Enter") return;
    if (e.target.id === "novel-search") {
      e.preventDefault();
      state.novels.keyword = e.target.value.trim();
      state.novels.page = 1;
      renderNovels();
    } else if (e.target.id === "member-search") {
      e.preventDefault();
      state.membersKeyword = e.target.value.trim();
      renderMembers();
    } else if (e.target.id === "edit-tag-input") {
      e.preventDefault();
      addTag();
    } else if (e.target.id === "login-username" || e.target.id === "login-password") {
      e.preventDefault();
      handleLogin(e);
    }
  });

  document.addEventListener("input", function (e) {
    if (e.target.id === "edit-summary") {
      var hint = e.target.nextElementSibling;
      if (hint && hint.classList.contains("field-hint")) {
        hint.textContent = e.target.value.length + " / 1200";
      }
    }
  });

  /* ---------- login screen events ---------- */
  $("#login-form").addEventListener("submit", handleLogin);
  $("#fill-demo").addEventListener("click", function () {
    $("#login-username").value = "admin";
    $("#login-password").value = "123456";
    $("#login-error").classList.remove("show");
  });
  $("#admin-logout").addEventListener("click", handleLogout);

  /* ---------- init ---------- */
  function init() {
    hydrateIcons();
    var logged = false;
    try { logged = sessionStorage.getItem(SESSION_KEY) === "1"; } catch (e) { /* ignore */ }
    if (logged) {
      showShell();
      renderView("dashboard");
    } else {
      showLogin();
    }
  }

  init();
})();
