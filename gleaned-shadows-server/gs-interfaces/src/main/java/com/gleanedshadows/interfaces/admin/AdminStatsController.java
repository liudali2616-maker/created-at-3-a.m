package com.gleanedshadows.interfaces.admin;

import com.gleanedshadows.application.stats.StatsQueryService;
import com.gleanedshadows.common.result.Result;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/admin/v1/stats")
public class AdminStatsController {

    private final StatsQueryService statsQueryService;

    public AdminStatsController(StatsQueryService statsQueryService) {
        this.statsQueryService = statsQueryService;
    }

    @GetMapping("/overview")
    public Result<StatsQueryService.StatsOverviewDTO> overview() {
        return Result.ok(statsQueryService.overview());
    }
}
