package com.gleanedshadows.domain.novel.repository;

import com.gleanedshadows.domain.novel.model.Chapter;
import com.gleanedshadows.domain.novel.model.ChapterDetail;
import com.gleanedshadows.domain.novel.model.ChapterDraft;

import java.util.List;
import java.util.Optional;

/**
 * 章节仓储端口。章节元数据与正文分表存储，由同一仓储维护一致性。
 */
public interface ChapterRepository {

    void insertAll(Long novelId, List<ChapterDraft> drafts);

    void insert(Long novelId, ChapterDraft draft);

    void updateTitle(Long chapterId, String title);

    void updateContent(Long chapterId, String content, int wordCount);

    /**
     * 调整章节所属卷，volumeId 为 null 表示移出卷。
     */
    void updateVolume(Long chapterId, Long volumeId);

    /**
     * 清空某卷下所有章节的归属，用于删除卷。
     */
    void clearVolume(Long volumeId);

    void deleteById(Long chapterId);

    void deleteByNovelId(Long novelId);

    List<Chapter> findByNovelId(Long novelId);

    /**
     * 仅查询章节元数据（不加载正文大字段）。
     */
    Optional<Chapter> findMetaById(Long chapterId);

    /**
     * 按小说与序号查询单章元数据，用于上下移动查找相邻章节。
     */
    Optional<Chapter> findByNovelIdAndSeq(Long novelId, int seq);

    Optional<ChapterDetail> findDetailById(Long chapterId);

    Optional<String> findContentById(Long chapterId);

    int maxSeq(Long novelId);

    /**
     * 按当前顺序将序号重排为 1..N，用于删除章节后消除空号。
     */
    void renumber(Long novelId);

    /**
     * 按给定章节顺序把序号重排为 1..N，用于拖拽排序；ids 必须覆盖该小说全部章节。
     */
    void reorder(Long novelId, List<Long> orderedChapterIds);

    /**
     * 交换两章序号，用于上下移动。实现需规避 (novel_id, seq) 唯一约束冲突。
     */
    void swapSeq(Long novelId, Long firstChapterId, Long secondChapterId);
}
