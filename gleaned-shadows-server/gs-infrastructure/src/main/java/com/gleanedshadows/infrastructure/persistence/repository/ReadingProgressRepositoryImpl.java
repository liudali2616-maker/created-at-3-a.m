package com.gleanedshadows.infrastructure.persistence.repository;

import com.baomidou.mybatisplus.core.toolkit.Wrappers;
import com.gleanedshadows.common.util.Ids;
import com.gleanedshadows.domain.bookshelf.model.ReadingProgress;
import com.gleanedshadows.domain.bookshelf.repository.ReadingProgressRepository;
import com.gleanedshadows.infrastructure.persistence.entity.ReadingProgressDO;
import com.gleanedshadows.infrastructure.persistence.mapper.ReadingProgressMapper;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.stereotype.Repository;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Optional;

@Repository
public class ReadingProgressRepositoryImpl implements ReadingProgressRepository {

    private final ReadingProgressMapper readingProgressMapper;

    public ReadingProgressRepositoryImpl(ReadingProgressMapper readingProgressMapper) {
        this.readingProgressMapper = readingProgressMapper;
    }

    @Override
    public Optional<ReadingProgress> findByMemberAndNovel(Long memberId, Long novelId) {
        return Optional.ofNullable(readingProgressMapper.selectOne(
                        Wrappers.<ReadingProgressDO>lambdaQuery()
                                .eq(ReadingProgressDO::getMemberId, memberId)
                                .eq(ReadingProgressDO::getNovelId, novelId)))
                .map(this::toDomain);
    }

    @Override
    public List<ReadingProgress> findByMemberId(Long memberId) {
        return readingProgressMapper.selectList(Wrappers.<ReadingProgressDO>lambdaQuery()
                        .eq(ReadingProgressDO::getMemberId, memberId))
                .stream().map(this::toDomain).toList();
    }

    @Override
    public void save(ReadingProgress progress) {
        ReadingProgressDO existing = readingProgressMapper.selectOne(
                Wrappers.<ReadingProgressDO>lambdaQuery()
                        .eq(ReadingProgressDO::getMemberId, progress.memberId())
                        .eq(ReadingProgressDO::getNovelId, progress.novelId()));
        LocalDateTime now = LocalDateTime.now();
        if (existing == null) {
            ReadingProgressDO data = new ReadingProgressDO();
            data.setId(progress.id() == null ? Ids.nextId() : progress.id());
            data.setMemberId(progress.memberId());
            data.setNovelId(progress.novelId());
            data.setChapterId(progress.chapterId());
            data.setChapterSeq(progress.chapterSeq());
            data.setPercent(progress.percent());
            data.setCreatedAt(now);
            data.setUpdatedAt(now);
            try {
                readingProgressMapper.insert(data);
                return;
            } catch (DuplicateKeyException ignored) {
                // 并发首次上报触发唯一键冲突时退化为更新
            }
        }
        readingProgressMapper.update(null, Wrappers.<ReadingProgressDO>lambdaUpdate()
                .eq(ReadingProgressDO::getMemberId, progress.memberId())
                .eq(ReadingProgressDO::getNovelId, progress.novelId())
                .set(ReadingProgressDO::getChapterId, progress.chapterId())
                .set(ReadingProgressDO::getChapterSeq, progress.chapterSeq())
                .set(ReadingProgressDO::getPercent, progress.percent())
                .set(ReadingProgressDO::getUpdatedAt, now));
    }

    private ReadingProgress toDomain(ReadingProgressDO data) {
        return new ReadingProgress(data.getId(), data.getMemberId(), data.getNovelId(),
                data.getChapterId(), data.getChapterSeq() == null ? 0 : data.getChapterSeq(),
                data.getPercent() == null ? 0 : data.getPercent(), data.getUpdatedAt());
    }
}
