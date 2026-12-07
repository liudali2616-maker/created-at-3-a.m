/* ============================================================
   API stub layer — signatures mirror the future REST API.
   Every function returns the `data` field of the unified envelope:
     { code: 0, message: "ok", data: ..., traceId: "..." }
   Replace each implementation with fetch() later; keep the shape.
   ============================================================ */
(function () {
  function delay(ms) {
    return new Promise(function (resolve) { setTimeout(resolve, ms); });
  }

  function ok(data) {
    return data;
  }

  function fail(code, message) {
    var err = new Error(message);
    err.code = code;
    return Promise.reject(err);
  }

  var api = {
    /* GET /api/v1/home */
    home: async function () {
      await delay(320);
      var published = DB.novels.filter(function (n) { return n.status === "PUBLISHED"; });
      var latest = published.slice().sort(function (a, b) {
        return String(b.publishedAt).localeCompare(String(a.publishedAt));
      });
      var hot = published.slice().sort(function (a, b) { return b.views - a.views; });
      return ok({
        featured: latest[0],
        categories: DB.categories,
        latest: latest.slice(0, 6),
        hot: hot.slice(0, 4)
      });
    },

    /* GET /api/v1/categories */
    categories: async function () {
      await delay(160);
      return ok(DB.categories);
    },

    /* GET /api/v1/novels?page&size&categoryId&keyword&sort */
    listNovels: async function (params) {
      var p = params || {};
      await delay(300);
      var list = DB.novels.filter(function (n) { return n.status === "PUBLISHED"; });
      if (p.categoryId && p.categoryId !== "all") {
        list = list.filter(function (n) { return n.categoryId === p.categoryId; });
      }
      if (p.keyword) {
        var kw = String(p.keyword).trim();
        list = list.filter(function (n) {
          return n.title.indexOf(kw) > -1 || n.author.indexOf(kw) > -1 ||
            n.tags.join(" ").indexOf(kw) > -1;
        });
      }
      if (p.sort === "hot") {
        list.sort(function (a, b) { return b.views - a.views; });
      } else {
        list.sort(function (a, b) { return String(b.publishedAt).localeCompare(String(a.publishedAt)); });
      }
      var page = p.page || 1;
      var size = p.size || 20;
      return ok({
        page: page,
        size: size,
        total: list.length,
        pages: Math.max(1, Math.ceil(list.length / size)),
        records: list.slice((page - 1) * size, page * size)
      });
    },

    /* GET /api/v1/novels/{id} */
    getNovel: async function (id) {
      await delay(220);
      var n = DB.findNovel(id);
      if (!n || n.status !== "PUBLISHED") return fail(60001, "小说未发布或已下线");
      return ok(n);
    },

    /* GET /api/v1/novels/{id}/chapters */
    getChapters: async function (novelId) {
      await delay(180);
      var n = DB.findNovel(novelId);
      if (!n) return fail(40401, "小说不存在");
      return ok(n.chapters || []);
    },

    /* GET /api/v1/chapters/{id} */
    getChapter: async function (chapterId) {
      await delay(240);
      var parts = String(chapterId).split("-c");
      var novelId = parts[0];
      var seq = Number(parts[1]);
      var n = DB.findNovel(novelId);
      if (!n || !n.chapters) return fail(40401, "章节不存在");
      var idx = n.chapters.findIndex(function (c) { return c.seq === seq; });
      if (idx < 0) return fail(40401, "章节不存在");
      var c = n.chapters[idx];
      var prev = idx > 0 ? n.chapters[idx - 1] : null;
      var next = idx < n.chapters.length - 1 ? n.chapters[idx + 1] : null;
      return ok({
        chapterId: c.id,
        novelId: n.id,
        novelTitle: n.title,
        seq: c.seq,
        title: c.title,
        content: c._content || DB.chapterContent(n.id, c.seq),
        wordCount: c.wordCount,
        prevChapterId: prev ? prev.id : null,
        nextChapterId: next ? next.id : null,
        totalChapters: n.chapters.length,
        percent: Math.round((c.seq / n.chapters.length) * 100)
      });
    },

    /* POST /api/v1/auth/wechat/login  { code } */
    wechatLogin: async function (code) {
      await delay(700);
      if (!code) return fail(40001, "缺少微信登录凭证");
      return ok({
        token: "demo_member_token_" + Date.now(),
        member: { id: "m8", nickname: "纸飞机", avatarText: "纸" }
      });
    },

    /* GET /api/v1/auth/me */
    getMe: async function () {
      await delay(140);
      return ok({ id: "m8", nickname: "纸飞机", avatarText: "纸" });
    },

    /* GET /api/v1/bookshelf */
    bookshelf: async function () {
      await delay(240);
      return ok([]);
    },

    /* PUT /api/v1/bookshelf/{novelId} */
    addToShelf: async function (novelId) {
      await delay(180);
      return ok({ novelId: novelId });
    },

    /* DELETE /api/v1/bookshelf/{novelId} */
    removeFromShelf: async function (novelId) {
      await delay(160);
      return ok({ novelId: novelId });
    },

    /* PUT /api/v1/bookshelf/{novelId}/progress */
    saveProgress: async function (novelId, payload) {
      await delay(120);
      return ok({ novelId: novelId, percent: payload.percent });
    },

    /* ---------------- admin ---------------- */

    /* POST /admin/v1/auth/login */
    adminLogin: async function (username, password) {
      await delay(520);
      if (username !== "admin" || password !== "123456") {
        return fail(40001, "账号或密码不正确");
      }
      return ok({ token: "demo_admin_token", admin: { nickname: "内容管理员", role: "ADMIN" } });
    },

    /* GET /admin/v1/stats/overview */
    adminOverview: async function () {
      await delay(280);
      var published = DB.novels.filter(function (n) { return n.status === "PUBLISHED"; });
      var chapters = DB.novels.reduce(function (sum, n) { return sum + (n.chapterCount || 0); }, 0);
      var views = DB.novels.reduce(function (sum, n) { return sum + (n.views || 0); }, 0);
      return ok({
        novelTotal: DB.novels.length + DB.drafts.length,
        publishedTotal: published.length,
        chapterTotal: chapters,
        memberTotal: DB.members.length,
        viewTotal: views,
        recentImports: DB.recentImports,
        topNovels: DB.novels.slice().sort(function (a, b) { return b.views - a.views; }).slice(0, 5)
      });
    },

    /* GET /admin/v1/novels?page&size&keyword&categoryId&status */
    adminListNovels: async function (params) {
      var p = params || {};
      await delay(260);
      var list = DB.allNovels.slice();
      if (p.keyword) {
        var kw = String(p.keyword).trim();
        list = list.filter(function (n) {
          return n.title.indexOf(kw) > -1 || n.author.indexOf(kw) > -1;
        });
      }
      if (p.categoryId && p.categoryId !== "all") {
        list = list.filter(function (n) { return n.categoryId === p.categoryId; });
      }
      if (p.status && p.status !== "all") {
        list = list.filter(function (n) { return n.status === p.status; });
      }
      list.sort(function (a, b) { return String(b.updatedAt).localeCompare(String(a.updatedAt)); });
      var page = p.page || 1;
      var size = p.size || 8;
      return ok({
        page: page, size: size, total: list.length,
        pages: Math.max(1, Math.ceil(list.length / size)),
        records: list.slice((page - 1) * size, page * size)
      });
    },

    /* GET /admin/v1/novels/{id} */
    adminGetNovel: async function (id) {
      await delay(180);
      var n = DB.findNovel(id);
      return n ? ok(n) : fail(40401, "小说不存在");
    },

    /* POST /admin/v1/novels | PUT /admin/v1/novels/{id} */
    adminSaveNovel: async function (payload) {
      await delay(420);
      var n = payload.id ? DB.findNovel(payload.id) : null;
      if (!n) {
        n = {
          id: "n" + Date.now(),
          chapters: [],
          views: 0,
          shelf: 0,
          chapterCount: 0,
          wordCount: 0,
          publishedAt: "",
          status: "DRAFT"
        };
        DB.novels.push(n);
        DB.allNovels.push(n);
      }
      n.title = payload.title;
      n.author = payload.author;
      n.categoryId = payload.categoryId;
      n.category = DB.categoryName(payload.categoryId);
      n.tags = payload.tags || [];
      n.summary = payload.summary || "";
      n.status = payload.status || n.status || "DRAFT";
      n.updatedAt = nowText();
      if (n.status === "PUBLISHED" && !n.publishedAt) n.publishedAt = todayText();
      return ok(n);
    },

    /* DELETE /admin/v1/novels/{id} */
    adminDeleteNovel: async function (id) {
      await delay(300);
      var n = DB.findNovel(id);
      if (!n) return fail(40401, "小说不存在");
      if (n.status === "PUBLISHED") return fail(40901, "已发布小说不能直接删除，请先下线");
      DB.novels = DB.novels.filter(function (x) { return x.id !== id; });
      DB.drafts = DB.drafts.filter(function (x) { return x.id !== id; });
      DB.allNovels = DB.novels.concat(DB.drafts);
      return ok({ id: id });
    },

    /* PUT /admin/v1/novels/{id}/status  { status } */
    adminSetStatus: async function (id, status) {
      await delay(300);
      var n = DB.findNovel(id);
      if (!n) return fail(40401, "小说不存在");
      if (status === "PUBLISHED" && (!n.chapters || !n.chapters.length)) {
        return fail(60001, "至少需要 1 个章节才能发布");
      }
      n.status = status;
      n.updatedAt = nowText();
      if (status === "PUBLISHED" && !n.publishedAt) n.publishedAt = todayText();
      return ok(n);
    },

    /* POST /admin/v1/files  (multipart) */
    adminUploadCover: async function (fileName) {
      await delay(600);
      return ok({ url: "https://cdn.example.com/covers/" + fileName });
    },

    /* POST /admin/v1/novels/import/preview  (multipart file) */
    adminPreviewImport: async function (fileName) {
      await delay(1200);
      var copy = JSON.parse(JSON.stringify(DB.importPreview));
      copy.fileName = fileName || copy.fileName;
      return ok(copy);
    },

    /* POST /admin/v1/novels/import/confirm */
    adminConfirmImport: async function (payload) {
      await delay(900);
      var meta = payload.meta;
      var n = {
        id: "n" + Date.now(),
        title: meta.title,
        author: meta.author,
        categoryId: meta.categoryId,
        category: DB.categoryName(meta.categoryId),
        tags: meta.tags || [],
        summary: meta.summary || "",
        theme: "mist",
        wordCount: 0,
        chapterCount: 0,
        views: 0,
        shelf: 0,
        status: payload.publish ? "PUBLISHED" : "DRAFT",
        updatedAt: nowText(),
        publishedAt: payload.publish ? todayText() : "",
        chapters: []
      };
      var chapters = (payload.chapters || []).filter(function (c) { return c.included; });
      chapters.forEach(function (c, i) {
        n.chapters.push({
          id: n.id + "-c" + (i + 1),
          seq: i + 1,
          title: c.title || ("第 " + (i + 1) + " 章"),
          wordCount: c.wordCount
        });
        n.wordCount += c.wordCount;
      });
      n.chapterCount = n.chapters.length;
      DB.novels.push(n);
      DB.allNovels.push(n);
      return ok({
        novelId: n.id,
        chapterCount: n.chapterCount,
        wordCount: n.wordCount,
        status: n.status
      });
    },

    /* GET /admin/v1/novels/{id}/chapters */
    adminChapters: async function (novelId) {
      await delay(220);
      var n = DB.findNovel(novelId);
      if (!n) return fail(40401, "小说不存在");
      return ok(n.chapters || []);
    },

    /* PUT /admin/v1/chapters/{id} | POST /admin/v1/novels/{id}/chapters */
    adminSaveChapter: async function (novelId, chapter) {
      await delay(300);
      var n = DB.findNovel(novelId);
      if (!n) return fail(40401, "小说不存在");
      n.chapters = n.chapters || [];
      if (chapter.id) {
        var c = n.chapters.find(function (x) { return x.id === chapter.id; });
        if (!c) return fail(40401, "章节不存在");
        c.title = chapter.title;
        if (typeof chapter.content === "string") c._content = chapter.content;
        return ok(c);
      }
      var seq = n.chapters.length + 1;
      var created = {
        id: n.id + "-c" + seq,
        seq: seq,
        title: chapter.title || ("第 " + seq + " 章"),
        wordCount: 1200,
        _content: chapter.content || ""
      };
      n.chapters.push(created);
      n.chapterCount = n.chapters.length;
      return ok(created);
    },

    /* DELETE /admin/v1/chapters/{id} */
    adminDeleteChapter: async function (novelId, chapterId) {
      await delay(260);
      var n = DB.findNovel(novelId);
      if (!n) return fail(40401, "小说不存在");
      n.chapters = (n.chapters || []).filter(function (c) { return c.id !== chapterId; });
      n.chapters.forEach(function (c, i) { c.seq = i + 1; });
      n.chapterCount = n.chapters.length;
      return ok({ novelId: novelId });
    },

    /* PUT /admin/v1/chapters/{id}/move  { direction: up|down } */
    adminMoveChapter: async function (novelId, chapterId, direction) {
      await delay(200);
      var n = DB.findNovel(novelId);
      if (!n) return fail(40401, "小说不存在");
      var list = n.chapters || [];
      var i = list.findIndex(function (c) { return c.id === chapterId; });
      var j = direction === "up" ? i - 1 : i + 1;
      if (i < 0 || j < 0 || j >= list.length) return fail(40901, "已经到边界了");
      var tmp = list[i];
      list[i] = list[j];
      list[j] = tmp;
      list.forEach(function (c, k) { c.seq = k + 1; });
      return ok(list);
    },

    /* GET /admin/v1/members?keyword */
    adminMembers: async function (keyword) {
      await delay(220);
      var list = DB.members.slice();
      if (keyword) {
        list = list.filter(function (m) {
          return m.nickname.indexOf(keyword) > -1 || m.openid.indexOf(keyword) > -1;
        });
      }
      return ok(list);
    },

    /* GET /admin/v1/categories */
    adminCategories: async function () {
      await delay(180);
      return ok(DB.categories.map(function (c) {
        var count = DB.novels.filter(function (n) { return n.categoryId === c.id; }).length;
        return Object.assign({}, c, { count: count });
      }));
    },

    /* POST /admin/v1/categories */
    adminSaveCategory: async function (name, sort) {
      await delay(280);
      if (!name) return fail(40001, "分类名称不能为空");
      if (DB.categories.some(function (c) { return c.name === name; })) {
        return fail(40901, "分类名称已存在");
      }
      var c = { id: "c" + Date.now(), name: name, sort: sort || DB.categories.length + 1 };
      DB.categories.push(c);
      return ok(c);
    },

    /* DELETE /admin/v1/categories/{id} */
    adminDeleteCategory: async function (id) {
      await delay(260);
      var used = DB.novels.some(function (n) { return n.categoryId === id; });
      if (used) return fail(40901, "该分类下仍有小说，无法删除");
      DB.categories = DB.categories.filter(function (c) { return c.id !== id; });
      return ok({ id: id });
    }
  };

  function nowText() {
    var d = new Date();
    function p(n) { return String(n).padStart(2, "0"); }
    return d.getFullYear() + "-" + p(d.getMonth() + 1) + "-" + p(d.getDate()) +
      " " + p(d.getHours()) + ":" + p(d.getMinutes());
  }

  function todayText() {
    return nowText().slice(0, 10);
  }

  window.GS = { api: api, delay: delay };
})();
