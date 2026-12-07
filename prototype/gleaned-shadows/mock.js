/* ============================================================
   Mock data — single source of truth for the prototype.
   Business-realistic Chinese copy. No lorem ipsum.
   ============================================================ */
(function () {
  var categories = [
    { id: "c1", name: "悬疑", sort: 1 },
    { id: "c2", name: "科幻", sort: 2 },
    { id: "c3", name: "都市", sort: 3 },
    { id: "c4", name: "古言", sort: 4 },
    { id: "c5", name: "幻想", sort: 5 },
    { id: "c6", name: "散文", sort: 6 }
  ];

  var themes = ["mist", "ember", "moss", "dusk", "sand", "slate", "pine", "ink"];

  var chapterPools = {
    n1: ["灯塔熄灭的十三秒", "没有寄件人的信", "三年前的守塔人", "雾里的脚步声", "邮局的第三个窗口", "潮汐表上的缺口", "旧照片里的陌生人", "退潮之后", "第十三封信", "海雾散尽时"],
    n2: ["第二个月亮", "失眠者频道", "失重旅馆", "记忆回收站", "地球背面", "静默协议", "光年之外的留言", "最后一次日出", "环形山", "归航"],
    n3: ["雨天营业", "黑胶与红茶", "B 面的秘密", "旧友来访", "没有唱完的歌", "店主的抽屉", "午后三点", "唱片编号 07", "雨停之后", "关门之前"],
    n4: ["雪封北境", "废公主", "使臣的棋局", "城外三十里", "一盏冷茶", "宫墙之下", "不说话的琴师", "雪夜密谈", "第三道诏书", "春信未至"],
    n5: ["拾光的人", "遗落的黄昏", "玻璃罐里的雨", "别人的童年", "一段无名记忆", "光与灰", "拾光者的规矩", "空白的相册", "归还", "自己的记忆"],
    n6: ["南风过境", "重新开门的影院", "第七排座位", "旧电影票", "小城的夏天", "缺席的七年", "没有寄出的明信片", "散场之后", "南风再起", "片尾曲"],
    n7: ["河底的餐具", "打捞队", "第二现场", "沉默的目击者", "水位下降", "暗流", "失踪的第七天", "对岸的灯", "供词", "河面之下"],
    n8: ["残卷", "死去的恒星", "考古队", "星图缺口", "信号源", "深空静默", "第三颗行星", "等待的人", "返航坐标", "星图之外"],
    n9: ["长安十二时", "不会响的铜铃", "失踪的更夫", "西市灯影", "夜禁之前", "大理寺旧案", "第十二个时辰", "铜铃响了", "城门将闭", "长安未眠"],
    n10: ["纸上的海", "抽屉里的潮声", "蓝色颜料", "画框之外", "退潮的下午", "海鸥", "未完成的浪", "纸页上的盐", "潮汐", "把海折起来"],
    n11: ["第一个春天", "无人认领", "第三个春天", "她的房间", "旧毛衣", "春天的清单", "去看海", "认领自己", "风向变了", "春天之后"],
    n12: ["守夜人手册", "不要敲门", "凌晨三点十七分", "走廊尽头", "第七个住户", "规则之外", "替班的人", "天亮之前", "手册最后一页", "下一个守夜人"]
  };

  var genericTitles = ["夜行者", "潮声之外", "无人回信", "旧楼梯", "玻璃后的灯", "雨停之前", "第七码头", "空房间", "白色噪点", "没有风的下午", "钟表店", "路灯熄灭", "纸页边缘", "远处的汽笛", "沉默的证词", "第三封信", "暗处的光", "归途", "最后一班船", "雾散之后", "影子", "窗台上的灰", "未完成的句子", "凌晨的电台", "回声", "缺席的人", "旧地图", "失物招领", "无声告白", "一页之间"];

  var paragraphs = [
    "雨是后半夜落下来的。先是屋檐上零星几声，像有人在远处翻书，后来就连成一片，把整条街洗得发亮。",
    "他把窗推开一条缝，冷气带着潮味挤进来。楼下的路灯亮着，光晕里浮着细小的水尘，像一场没有落地的雪。",
    "很多年以后他才明白，有些告别并不发生在站台，也不发生在门口，而是发生在一个再普通不过的下午，你忽然决定不再等一封回信。",
    "桌上的茶凉了。杯壁留下一圈浅褐色的痕，像地图上被反复摩挲过的海岸线。",
    "她说话很慢，每个字都像从很深的井里提上来，带着凉意，也带着一点不肯松手的重量。",
    "走廊尽头有一扇窗，窗外是另一栋楼的墙。可每天清晨，总有一只鸟停在那里，叫三声，然后飞走。",
    "凌晨三点，城市像一台暂时停机的机器。只有便利店的白光还亮着，收银员趴在柜台上，梦里大概也在找零钱。",
    "他数着楼梯的台阶，一共十七级。第十八级始终没有出现，就像故事里那个永远没有回来的人。",
    "风从海面吹来，带着盐和铁锈的味道。远处的灯塔转了一圈，又一圈，像谁在黑里缓慢地眨眼。",
    "她把信纸对折，再对折，最后折成很小的一块，塞进外套内袋。那个位置靠近心脏，走路时能感觉到纸的棱角。",
    "街角的梧桐落了一地叶子，清洁工没有扫。他说，再等等，等最后一片也落了，一起扫。",
    "录音机里传来一段很轻的杂音，像有人在雪地里走。再听下去，才分辨出那是一个人在很小声地哭。",
    "他记得那天的每一个细节：桌布的颜色、杯子的缺口、她左手无名指上淡淡的勒痕。唯独想不起她最后说了什么。",
    "车站的钟慢了三分钟。就是这三分钟，让两个人隔着检票口，谁也没有先开口。",
    "屋子里很安静，安静到能听见冰箱运转的声音。那声音忽远忽近，像某种笨拙的陪伴。",
    "她喜欢在下雨天整理旧物。照片、车票、过期的优惠券，每一样都通向一个已经关门的地方。",
    "灯灭之后，房间并没有完全黑下来。窗帘缝里漏进一线街光，正好落在墙上的那幅画上，画里的海因此有了一点波纹。",
    "他说，人这一生要经过很多个夜晚，但真正记住的只有几个。剩下的，都被睡眠悄悄收走了。",
    "天亮之前，雨停了。积水映着灰蓝色的天，几只麻雀落下来喝水，又很快飞走，像什么都没有发生过。",
    "后来他们把灯留着，谁也没有去关。那盏灯亮了很多年，直到整条街都拆了，也没人说得清它在等谁。"
  ];

  var novels = [
    {
      id: "n1", title: "雾港来信", author: "沈砚", category: "悬疑", categoryId: "c1",
      tags: ["推理", "海港", "群像"], theme: "mist",
      summary: "雾港的灯塔在凌晨三点熄灭十三秒。第二天，邮差送来一封没有寄件人的信，收信人却是三年前失踪的守塔人。",
      wordCount: 186400, chapterCount: 42, views: 128400, shelf: 3921,
      status: "PUBLISHED", updatedAt: "2026-12-05 23:10", publishedAt: "2026-10-18"
    },
    {
      id: "n2", title: "第三夜的月亮", author: "顾长明", category: "科幻", categoryId: "c2",
      tags: ["近未来", "记忆", "悬念"], theme: "slate",
      summary: "月球背面出现第二个月亮的那晚，所有失眠者都收到了同一条语音。语音里只有一句话：别抬头。",
      wordCount: 231000, chapterCount: 56, views: 96500, shelf: 2810,
      status: "PUBLISHED", updatedAt: "2026-12-04 21:42", publishedAt: "2026-11-02"
    },
    {
      id: "n3", title: "旧唱片店", author: "林晚", category: "都市", categoryId: "c3",
      tags: ["治愈", "音乐", "小店"], theme: "sand",
      summary: "城南的唱片店只在雨天营业。店主说，每张唱片里都住着一个没说完的故事。",
      wordCount: 128700, chapterCount: 32, views: 76100, shelf: 2210,
      status: "PUBLISHED", updatedAt: "2026-12-03 19:20", publishedAt: "2026-09-27"
    },
    {
      id: "n4", title: "雪落无声", author: "苏禾", category: "古言", categoryId: "c4",
      tags: ["宫廷", "权谋", "慢热"], theme: "dusk",
      summary: "北境大雪封城的第七日，被废的公主敲开了敌国使臣的门。她只说了一句话：我知道你们要找的东西在哪。",
      wordCount: 342000, chapterCount: 88, views: 152300, shelf: 5120,
      status: "PUBLISHED", updatedAt: "2026-12-06 10:05", publishedAt: "2026-08-15"
    },
    {
      id: "n5", title: "拾光者", author: "陈默", category: "幻想", categoryId: "c5",
      tags: ["奇幻", "成长", "群像"], theme: "moss",
      summary: "拾光者以他人遗落的记忆为食。直到他捡到一段属于自己的记忆。",
      wordCount: 205600, chapterCount: 48, views: 68700, shelf: 1980,
      status: "PUBLISHED", updatedAt: "2026-12-02 16:33", publishedAt: "2026-10-30"
    },
    {
      id: "n6", title: "南风过境", author: "江屿", category: "都市", categoryId: "c3",
      tags: ["现实", "爱情", "小城"], theme: "pine",
      summary: "南风过境的那天，小城唯一的电影院重新开门，而她已经离开了七年。",
      wordCount: 156800, chapterCount: 39, views: 58900, shelf: 1620,
      status: "PUBLISHED", updatedAt: "2026-11-29 22:18", publishedAt: "2026-10-06"
    },
    {
      id: "n7", title: "暗河", author: "周野", category: "悬疑", categoryId: "c1",
      tags: ["犯罪", "心理", "双线"], theme: "ember",
      summary: "河底捞起的不是尸体，而是一整套没有洗过的餐具。打捞队的人说，那套餐具摆得整整齐齐，像一场没开始的晚饭。",
      wordCount: 274500, chapterCount: 66, views: 118200, shelf: 3480,
      status: "PUBLISHED", updatedAt: "2026-12-05 08:47", publishedAt: "2026-09-12"
    },
    {
      id: "n8", title: "星图残卷", author: "白鹭", category: "科幻", categoryId: "c2",
      tags: ["太空", "考古", "冒险"], theme: "slate",
      summary: "一张残缺的星图指向早已死亡的恒星，那里却有人在等。",
      wordCount: 198300, chapterCount: 45, views: 71200, shelf: 2040,
      status: "PUBLISHED", updatedAt: "2026-11-28 14:02", publishedAt: "2026-10-12"
    },
    {
      id: "n9", title: "长安十二时", author: "沈砚", category: "古言", categoryId: "c4",
      tags: ["唐风", "悬疑", "群像"], theme: "ember",
      summary: "长安城十二个时辰内接连失踪十二名更夫，唯一的线索是一枚不会响的铜铃。",
      wordCount: 301200, chapterCount: 74, views: 143600, shelf: 4680,
      status: "PUBLISHED", updatedAt: "2026-12-06 09:31", publishedAt: "2026-07-21"
    },
    {
      id: "n10", title: "纸上的海", author: "林晚", category: "幻想", categoryId: "c5",
      tags: ["散文", "海", "意识流"], theme: "mist",
      summary: "她把海画在纸上，潮声却从抽屉里传了出来。",
      wordCount: 98600, chapterCount: 26, views: 45300, shelf: 1210,
      status: "PUBLISHED", updatedAt: "2026-11-26 20:55", publishedAt: "2026-11-01"
    },
    {
      id: "n11", title: "无人认领的春天", author: "苏禾", category: "都市", categoryId: "c3",
      tags: ["现实", "女性", "成长"], theme: "sand",
      summary: "春天来了三次，她终于决定去认领那个被搁置了很久的自己。",
      wordCount: 167900, chapterCount: 41, views: 63400, shelf: 1750,
      status: "PUBLISHED", updatedAt: "2026-12-01 11:26", publishedAt: "2026-10-24"
    },
    {
      id: "n12", title: "守夜人手册", author: "顾长明", category: "悬疑", categoryId: "c1",
      tags: ["怪谈", "都市", "单元剧"], theme: "pine",
      summary: "守夜人手册第一条：凌晨三点到四点之间，不要回应任何敲门声。",
      wordCount: 218700, chapterCount: 52, views: 105100, shelf: 3120,
      status: "PUBLISHED", updatedAt: "2026-12-04 03:00", publishedAt: "2026-09-30"
    }
  ];

  // drafts for admin (not visible to readers)
  var drafts = [
    {
      id: "n13", title: "海雾里的名字", author: "沈砚", category: "悬疑", categoryId: "c1",
      tags: ["海港", "失踪"], theme: "mist",
      summary: "（草稿）雾港系列的番外，围绕失踪守塔人的女儿展开。",
      wordCount: 0, chapterCount: 0, views: 0, shelf: 0,
      status: "DRAFT", updatedAt: "2026-12-07 02:14", publishedAt: ""
    }
  ];

  // generate chapters deterministically
  function makeChapters(novel, index) {
    var pool = chapterPools[novel.id] || [];
    var list = [];
    for (var i = 1; i <= novel.chapterCount; i++) {
      var title;
      if (i <= pool.length) {
        title = pool[i - 1];
      } else {
        title = genericTitles[(i * 5 + index * 3) % genericTitles.length];
      }
      var words = 1800 + ((i * 137 + index * 211) % 3400);
      list.push({
        id: novel.id + "-c" + i,
        seq: i,
        title: title,
        wordCount: words
      });
    }
    return list;
  }

  novels.forEach(function (n, i) {
    n.theme = n.theme || themes[i % themes.length];
    n.chapters = makeChapters(n, i);
  });

  function chapterContent(novelId, seq) {
    var n = novels.find(function (x) { return x.id === novelId; });
    var seed = (Number(seq) || 1) + (n ? n.title.length : 0);
    var out = [];
    for (var i = 0; i < 8; i++) {
      out.push(paragraphs[(seed * 3 + i * 5) % paragraphs.length]);
    }
    return out.join("\n");
  }

  var members = [
    { id: "m1", nickname: "夜航船", openid: "oX7bq5••••••3f2a", shelf: 6, readHours: 42.5, joinedAt: "2026-09-18", status: 1 },
    { id: "m2", nickname: "半页书", openid: "oX7bq5••••••8c1d", shelf: 12, readHours: 86.2, joinedAt: "2026-08-02", status: 1 },
    { id: "m3", nickname: "山月不知", openid: "oX7bq5••••••1a7e", shelf: 3, readHours: 18.4, joinedAt: "2026-10-11", status: 1 },
    { id: "m4", nickname: "阿绿", openid: "oX7bq5••••••6d90", shelf: 9, readHours: 57.8, joinedAt: "2026-07-26", status: 1 },
    { id: "m5", nickname: "鹿鸣", openid: "oX7bq5••••••2b4c", shelf: 4, readHours: 23.1, joinedAt: "2026-11-03", status: 1 },
    { id: "m6", nickname: "十七", openid: "oX7bq5••••••9e5f", shelf: 1, readHours: 6.7, joinedAt: "2026-11-22", status: 1 },
    { id: "m7", nickname: "晚风", openid: "oX7bq5••••••4c8b", shelf: 7, readHours: 39.6, joinedAt: "2026-09-05", status: 1 },
    { id: "m8", nickname: "纸飞机", openid: "oX7bq5••••••0d3a", shelf: 2, readHours: 11.2, joinedAt: "2026-12-01", status: 1 }
  ];

  var importPreview = {
    fileName: "雾港来信-全本.txt",
    fileSize: 1887436,
    encoding: "UTF-8",
    totalChars: 186420,
    chapterCount: 36,
    avgChapterChars: 5178,
    warnings: [
      "第 12 章标题缺失，已自动编号为「第 12 章」",
      "第 27 章正文仅 86 字，已合并至下一章",
      "第 33 章超过 20000 字，已按段落拆分为上、中、下"
    ],
    chapters: []
  };

  (function () {
    var titles = chapterPools.n1.concat(genericTitles.slice(0, 26));
    for (var i = 1; i <= 36; i++) {
      var t = titles[(i - 1) % titles.length];
      if (i === 12) t = "第 12 章";
      importPreview.chapters.push({
        tempId: "t" + i,
        seq: i,
        title: t,
        wordCount: 2100 + ((i * 173) % 4300),
        preview: paragraphs[(i * 3) % paragraphs.length],
        included: true
      });
    }
  })();

  var recentImports = [
    { id: "i1", novelTitle: "雪落无声", fileName: "雪落无声_最终版.md", chapters: 88, words: 342000, status: "SUCCESS", operator: "admin", time: "2026-12-06 10:05" },
    { id: "i2", novelTitle: "长安十二时", fileName: "长安十二时.txt", chapters: 74, words: 301200, status: "SUCCESS", operator: "admin", time: "2026-12-06 09:31" },
    { id: "i3", novelTitle: "雾港来信", fileName: "雾港来信-全本.txt", chapters: 42, words: 186400, status: "SUCCESS", operator: "admin", time: "2026-12-05 23:10" },
    { id: "i4", novelTitle: "海雾里的名字", fileName: "海雾-DRAFT.txt", chapters: 0, words: 0, status: "FAILED", operator: "admin", time: "2026-12-05 22:48" }
  ];

  window.DB = {
    categories: categories,
    novels: novels,
    drafts: drafts,
    allNovels: novels.concat(drafts),
    members: members,
    importPreview: importPreview,
    recentImports: recentImports,
    chapterContent: chapterContent,
    categoryName: function (id) {
      var c = categories.find(function (x) { return x.id === id; });
      return c ? c.name : "未分类";
    },
    findNovel: function (id) {
      return novels.concat(drafts).find(function (x) { return x.id === id; }) || null;
    }
  };
})();
