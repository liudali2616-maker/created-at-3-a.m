package com.gleanedshadows.interfaces.app;

import com.gleanedshadows.application.home.HomeQueryService;
import com.gleanedshadows.common.result.Result;
import com.gleanedshadows.interfaces.config.PublicApiCache;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import tools.jackson.core.type.TypeReference;

import java.time.Duration;

@RestController
@RequestMapping("/api/v1/home")
public class AppHomeController {

    private static final TypeReference<HomeQueryService.HomeDTO> HOME_TYPE = new TypeReference<>() {
    };
    private static final Duration HOME_TTL = Duration.ofSeconds(90);

    private final HomeQueryService homeQueryService;
    private final PublicApiCache publicApiCache;

    public AppHomeController(HomeQueryService homeQueryService, PublicApiCache publicApiCache) {
        this.homeQueryService = homeQueryService;
        this.publicApiCache = publicApiCache;
    }

    @GetMapping
    public Result<HomeQueryService.HomeDTO> home() {
        HomeQueryService.HomeDTO data = publicApiCache.getOrLoad("home", HOME_TTL, HOME_TYPE,
                () -> homeQueryService.home());
        return Result.ok(data);
    }
}
