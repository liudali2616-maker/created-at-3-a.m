package com.gleanedshadows.interfaces.app;

import com.gleanedshadows.application.bookshelf.BookshelfService;
import com.gleanedshadows.application.bookshelf.ReadingProgressService;
import com.gleanedshadows.common.result.Result;
import com.gleanedshadows.interfaces.app.request.SaveProgressRequest;
import com.gleanedshadows.interfaces.app.vo.ShelfStatusVO;
import com.gleanedshadows.interfaces.config.StpMemberUtil;
import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

/**
 * 小程序书架与阅读进度接口（需成员登录）。
 */
@RestController
@RequestMapping("/api/v1/bookshelf")
public class AppBookshelfController {

    private final BookshelfService bookshelfService;
    private final ReadingProgressService readingProgressService;

    public AppBookshelfController(BookshelfService bookshelfService,
                                  ReadingProgressService readingProgressService) {
        this.bookshelfService = bookshelfService;
        this.readingProgressService = readingProgressService;
    }

    @GetMapping
    public Result<List<BookshelfService.BookshelfItemDTO>> list() {
        return Result.ok(bookshelfService.list(StpMemberUtil.getLoginIdAsLong()));
    }

    @GetMapping("/{novelId}/status")
    public Result<ShelfStatusVO> status(@PathVariable Long novelId) {
        boolean inShelf = bookshelfService.inShelf(StpMemberUtil.getLoginIdAsLong(), novelId);
        return Result.ok(new ShelfStatusVO(inShelf));
    }

    @PostMapping("/{novelId}")
    public Result<Void> add(@PathVariable Long novelId) {
        bookshelfService.add(StpMemberUtil.getLoginIdAsLong(), novelId);
        return Result.ok();
    }

    @DeleteMapping("/{novelId}")
    public Result<Void> remove(@PathVariable Long novelId) {
        bookshelfService.remove(StpMemberUtil.getLoginIdAsLong(), novelId);
        return Result.ok();
    }

    @PostMapping("/progress")
    public Result<Void> saveProgress(@Valid @RequestBody SaveProgressRequest request) {
        readingProgressService.save(StpMemberUtil.getLoginIdAsLong(),
                request.novelId(), request.chapterId());
        return Result.ok();
    }
}
