package com.gleanedshadows.interfaces.app;

import com.gleanedshadows.application.home.HomeQueryService;
import com.gleanedshadows.common.result.Result;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/v1/home")
public class AppHomeController {

    private final HomeQueryService homeQueryService;

    public AppHomeController(HomeQueryService homeQueryService) {
        this.homeQueryService = homeQueryService;
    }

    @GetMapping
    public Result<HomeQueryService.HomeDTO> home() {
        return Result.ok(homeQueryService.home());
    }
}
