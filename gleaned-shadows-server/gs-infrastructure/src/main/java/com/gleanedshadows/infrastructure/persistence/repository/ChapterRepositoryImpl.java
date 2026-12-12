package com.gleanedshadows.infrastructure.persistence.repository;

import com.baomidou.mybatisplus.core.toolkit.Wrappers;
import com.gleanedshadows.domain.novel.model.Chapter;
import com.gleanedshadows.domain.novel.model.ChapterDetail;
import com.gleanedshadows.domain.novel.model.ChapterDraft;
import com.gleanedshadows.domain.novel.repository.ChapterRepository;
import com.gleanedshadows.infrastructure.persistence.converter.ChapterConverter;
import com.gleanedshadows.infrastructure.persistence.entity.ChapterContentDO;
import com.gleanedshadows.infrastructure.persistence.entity.ChapterDO;
import com.gleanedshadows.infrastructure.persistence.mapper.ChapterContentMapper;
import com.gleanedshadows.infrastructure.persistence.mapper.ChapterMapper;
import org.springframework.stereotype.Repository;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Optional;

@Repository
public class ChapterRepositoryImpl implements ChapterRepository {

    private final ChapterMapper chapterMapper;
    private final ChapterContentMapper chapterContentMapper;

    public ChapterRepositoryImpl(ChapterMapper chapterMapper,
                                 ChapterContentMapper chapterContentMapper) {
        this.chapterMapper = chapterMapper;
        this.chapterContentMapper = chapterContentMapper;
    }

    @Override
    public void insertAll(Long novelId, List<ChapterDraft> drafts) {
        if (drafts == null || drafts.isEmpty()) {
            return;
        }
        LocalDateTime now = LocalDateTime.now();
        List<ChapterDO> chapters = drafts.stream().map(draft -> {
            ChapterDO chapter = new ChapterDO();
            chapter.setId(draft.id());
            chapter.setNovelId(novelId);
            chapter.setVolumeId(draft.volumeId());
            chapter.setSeq(draft.seq());
            chapter.setTitle(draft.title());
            chapter.setWordCount(draft.wordCount());
            chapter.setStatus("PUBLISHED");
            chapter.setCreatedAt(now);
            chapter.setUpdatedAt(now);
            return chapter;
        }).toList();
        List<ChapterContentDO> contents = drafts.stream().map(draft -> {
            ChapterContentDO content = new ChapterContentDO();
            content.setChapterId(draft.id());
            content.setNovelId(novelId);
            content.setContent(draft.content());
            content.setCreatedAt(now);
            content.setUpdatedAt(now);
            return content;
        }).toList();
        chapterMapper.insert(chapters, 200);
        chapterContentMapper.insert(contents, 200);
    }

    @Override
    public void insert(Long novelId, ChapterDraft draft) {
        LocalDateTime now = LocalDateTime.now();
        ChapterDO chapter = new ChapterDO();
        chapter.setId(draft.id());
        chapter.setNovelId(novelId);
        chapter.setVolumeId(draft.volumeId());
        chapter.setSeq(draft.seq());
        chapter.setTitle(draft.title());
        chapter.setWordCount(draft.wordCount());
        chapter.setStatus("PUBLISHED");
        chapter.setCreatedAt(now);
        chapter.setUpdatedAt(now);
        chapterMapper.insert(chapter);

        ChapterContentDO content = new ChapterContentDO();
        content.setChapterId(draft.id());
        content.setNovelId(novelId);
        content.setContent(draft.content());
        content.setCreatedAt(now);
        content.setUpdatedAt(now);
        chapterContentMapper.insert(content);
    }

    @Override
    public void updateTitle(Long chapterId, String title) {
        chapterMapper.update(null, Wrappers.<ChapterDO>lambdaUpdate()
                .eq(ChapterDO::getId, chapterId)
                .set(ChapterDO::getTitle, title)
                .set(ChapterDO::getUpdatedAt, LocalDateTime.now()));
    }

    @Override
    public void updateContent(Long chapterId, String content, int wordCount) {
        LocalDateTime now = LocalDateTime.now();
        chapterContentMapper.update(null, Wrappers.<ChapterContentDO>lambdaUpdate()
                .eq(ChapterContentDO::getChapterId, chapterId)
                .set(ChapterContentDO::getContent, content)
                .set(ChapterContentDO::getUpdatedAt, now));
        chapterMapper.update(null, Wrappers.<ChapterDO>lambdaUpdate()
                .eq(ChapterDO::getId, chapterId)
                .set(ChapterDO::getWordCount, wordCount)
                .set(ChapterDO::getUpdatedAt, now));
    }

    @Override
    public void updateVolume(Long chapterId, Long volumeId) {
        chapterMapper.update(null, Wrappers.<ChapterDO>lambdaUpdate()
                .eq(ChapterDO::getId, chapterId)
                .set(ChapterDO::getVolumeId, volumeId)
                .set(ChapterDO::getUpdatedAt, LocalDateTime.now()));
    }

    @Override
    public void clearVolume(Long volumeId) {
        chapterMapper.update(null, Wrappers.<ChapterDO>lambdaUpdate()
                .eq(ChapterDO::getVolumeId, volumeId)
                .set(ChapterDO::getVolumeId, null)
                .set(ChapterDO::getUpdatedAt, LocalDateTime.now()));
    }

    @Override
    public void deleteById(Long chapterId) {
        chapterMapper.deleteById(chapterId);
        chapterContentMapper.deleteById(chapterId);
    }

    @Override
    public void deleteByNovelId(Long novelId) {
        chapterMapper.delete(Wrappers.<ChapterDO>lambdaQuery().eq(ChapterDO::getNovelId, novelId));
        chapterContentMapper.delete(Wrappers.<ChapterContentDO>lambdaQuery()
                .eq(ChapterContentDO::getNovelId, novelId));
    }

    @Override
    public List<Chapter> findByNovelId(Long novelId) {
        return chapterMapper.selectList(Wrappers.<ChapterDO>lambdaQuery()
                        .eq(ChapterDO::getNovelId, novelId)
                        .orderByAsc(ChapterDO::getSeq))
                .stream()
                .map(ChapterConverter::toDomain)
                .toList();
    }

    @Override
    public Optional<Chapter> findMetaById(Long chapterId) {
        ChapterDO chapter = chapterMapper.selectById(chapterId);
        return Optional.ofNullable(chapter).map(ChapterConverter::toDomain);
    }

    @Override
    public Optional<Chapter> findByNovelIdAndSeq(Long novelId, int seq) {
        ChapterDO chapter = chapterMapper.selectOne(Wrappers.<ChapterDO>lambdaQuery()
                .eq(ChapterDO::getNovelId, novelId)
                .eq(ChapterDO::getSeq, seq));
        return Optional.ofNullable(chapter).map(ChapterConverter::toDomain);
    }

    @Override
    public Optional<ChapterDetail> findDetailById(Long chapterId) {
        ChapterDO chapter = chapterMapper.selectById(chapterId);
        if (chapter == null) {
            return Optional.empty();
        }
        ChapterContentDO content = chapterContentMapper.selectById(chapterId);
        return Optional.of(ChapterConverter.toDetail(chapter, content));
    }

    @Override
    public Optional<String> findContentById(Long chapterId) {
        ChapterContentDO content = chapterContentMapper.selectById(chapterId);
        return Optional.ofNullable(content).map(ChapterContentDO::getContent);
    }

    @Override
    public int maxSeq(Long novelId) {
        List<ChapterDO> records = chapterMapper.selectList(Wrappers.<ChapterDO>lambdaQuery()
                .eq(ChapterDO::getNovelId, novelId)
                .orderByDesc(ChapterDO::getSeq)
                .last("LIMIT 1"));
        return records.stream().findFirst().map(ChapterDO::getSeq).orElse(0);
    }

    @Override
    public void renumber(Long novelId) {
        List<Chapter> chapters = findByNovelId(novelId);
        int expected = 1;
        for (Chapter chapter : chapters) {
            if (chapter.seq() != expected) {
                chapterMapper.update(null, Wrappers.<ChapterDO>lambdaUpdate()
                        .eq(ChapterDO::getId, chapter.id())
                        .set(ChapterDO::getSeq, expected)
                        .set(ChapterDO::getUpdatedAt, LocalDateTime.now()));
            }
            expected++;
        }
    }

    @Override
    public void reorder(Long novelId, List<Long> orderedChapterIds) {
        // 先把序号整体取负，避免 (novel_id, seq) 唯一约束在重排过程中冲突
        chapterMapper.update(null, Wrappers.<ChapterDO>lambdaUpdate()
                .eq(ChapterDO::getNovelId, novelId)
                .setSql("seq = -seq"));
        int seq = 1;
        LocalDateTime now = LocalDateTime.now();
        for (Long chapterId : orderedChapterIds) {
            chapterMapper.update(null, Wrappers.<ChapterDO>lambdaUpdate()
                    .eq(ChapterDO::getId, chapterId)
                    .set(ChapterDO::getSeq, seq)
                    .set(ChapterDO::getUpdatedAt, now));
            seq++;
        }
    }

    @Override
    public void swapSeq(Long novelId, Long firstChapterId, Long secondChapterId) {
        ChapterDO first = chapterMapper.selectById(firstChapterId);
        ChapterDO second = chapterMapper.selectById(secondChapterId);
        if (first == null || second == null) {
            return;
        }
        LocalDateTime now = LocalDateTime.now();
        chapterMapper.update(null, Wrappers.<ChapterDO>lambdaUpdate()
                .eq(ChapterDO::getId, firstChapterId)
                .set(ChapterDO::getSeq, -1)
                .set(ChapterDO::getUpdatedAt, now));
        chapterMapper.update(null, Wrappers.<ChapterDO>lambdaUpdate()
                .eq(ChapterDO::getId, secondChapterId)
                .set(ChapterDO::getSeq, first.getSeq())
                .set(ChapterDO::getUpdatedAt, now));
        chapterMapper.update(null, Wrappers.<ChapterDO>lambdaUpdate()
                .eq(ChapterDO::getId, firstChapterId)
                .set(ChapterDO::getSeq, second.getSeq())
                .set(ChapterDO::getUpdatedAt, now));
    }
}
