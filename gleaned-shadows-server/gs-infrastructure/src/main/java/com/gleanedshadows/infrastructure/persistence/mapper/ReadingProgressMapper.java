package com.gleanedshadows.infrastructure.persistence.mapper;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.gleanedshadows.infrastructure.persistence.entity.ReadingProgressDO;
import org.apache.ibatis.annotations.Mapper;

@Mapper
public interface ReadingProgressMapper extends BaseMapper<ReadingProgressDO> {
}
