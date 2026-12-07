package com.gleanedshadows.application.home;

import com.gleanedshadows.application.category.CategoryQueryService;
import com.gleanedshadows.application.novel.NovelAssembler;
import com.gleanedshadows.application.novel.dto.NovelDTO;
import com.gleanedshadows.domain.novel.model.NovelQuery;
import com.gleanedshadows.domain.novel.model.NovelStatus;
import com.gleanedshadows.domain.novel.repository.NovelRepository;
import org.springframework.stereotype.Service;

import java.util.List;

/**
 * 用户端首页聚合：分类、精选、最近上架、热门在读。
 */
@Service
public class HomeQueryService {

    private final NovelRepository novelRepository;
    private final CategoryQueryService categoryQueryService;

    public HomeQueryService(NovelRepository novelRepository,
                            CategoryQueryService categoryQueryService) {
        this.novelRepository = novelRepository;
        this.categoryQueryService = categoryQueryService;
    }

    public HomeDTO home() {
        List<NovelDTO> latest = novelRepository.findPage(
                        new NovelQuery(null, NovelStatus.PUBLISHED, null, NovelQuery.SORT_LATEST),
                        0, 8)
                .stream()
                .map(NovelAssembler::toDTO)
                .toList();
        List<NovelDTO> hot = novelRepository.findHot(6).stream()
                .map(NovelAssembler::toDTO)
                .toList();
        List<NovelDTO> featured = hot.stream().limit(3).toList();
        return new HomeDTO(categoryQueryService.publicList(), featured, latest, hot);
    }

    public record HomeDTO(List<CategoryQueryService.CategoryDTO> categories,
                          List<NovelDTO> featured,
                          List<NovelDTO> latest,
                          List<NovelDTO> hot) {
    }
}
