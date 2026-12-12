package com.gleanedshadows.interfaces.app;

import com.gleanedshadows.application.bookshelf.BookshelfService;
import com.gleanedshadows.application.bookshelf.ReadingProgressService;
import com.gleanedshadows.common.result.Result;
import com.gleanedshadows.interfaces.app.request.SaveProgressRequest;
import com.gleanedshadows.interfaces.app.vo.ShelfStatusVO;
import com.gleanedshadows.interfaces.config.StpMemberUtil;
import com.gleanedshadows.interfaces.config.UserApiCache;
import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import tools.jackson.core.type.TypeReference;

import java.time.Duration;
import java.util.List;

/**
 * 小程序书架与阅读进度接口（需成员登录）。
 */
@RestController
@RequestMapping("/api/v1/bookshelf")
public class AppBookshelfController {

    private static final TypeReference<List<BookshelfService.BookshelfItemDTO>> SHELF_TYPE =
            new TypeReference<>() {
            };
    private static final Duration SHELF_TTL = Duration.ofSeconds(30);

    private final BookshelfService bookshelfService;
    private final ReadingProgressService readingProgressService;
    private final UserApiCache userApiCache;

    public AppBookshelfController(BookshelfService bookshelfService,
                                  ReadingProgressService readingProgressService,
                                  UserApiCache userApiCache) {
        this.bookshelfService = bookshelfService;
        this.readingProgressService = readingProgressService;
        this.userApiCache = userApiCache;
    }

    /**
     * 书架列表按会员缓存 30 秒：小程序每次切到书架页都会请求，收藏/移除时立即失效。
     */
    @GetMapping
    public Result<List<BookshelfService.BookshelfItemDTO>> list() {
        Long memberId = StpMemberUtil.getLoginIdAsLong();
        List<BookshelfService.BookshelfItemDTO> data = userApiCache.getOrLoad("shelf:" + memberId,
                SHELF_TTL, SHELF_TYPE, () -> bookshelfService.list(memberId));
        return Result.ok(data);
    }

    @GetMapping("/{novelId}/status")
    public Result<ShelfStatusVO> status(@PathVariable Long novelId) {
        boolean inShelf = bookshelfService.inShelf(StpMemberUtil.getLoginIdAsLong(), novelId);
        return Result.ok(new ShelfStatusVO(inShelf));
    }

    @PostMapping("/{novelId}")
    public Result<Void> add(@PathVariable Long novelId) {
        Long memberId = StpMemberUtil.getLoginIdAsLong();
        bookshelfService.add(memberId, novelId);
        userApiCache.evict("shelf:" + memberId);
        return Result.ok();
    }

    @DeleteMapping("/{novelId}")
    public Result<Void> remove(@PathVariable Long novelId) {
        Long memberId = StpMemberUtil.getLoginIdAsLong();
        bookshelfService.remove(memberId, novelId);
        userApiCache.evict("shelf:" + memberId);
        return Result.ok();
    }

    @PostMapping("/progress")
    public Result<Void> saveProgress(@Valid @RequestBody SaveProgressRequest request) {
        readingProgressService.save(StpMemberUtil.getLoginIdAsLong(),
                request.novelId(), request.chapterId());
        return Result.ok();
    }
}
