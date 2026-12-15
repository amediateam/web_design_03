# V2 semantic recovery map

Targets marked HOLD are proposed paths, not created modules. Static call evidence is not runtime equivalence.

|Subsystem|Evidence|Target|Gate|
|---|---|---|---|
|navigation|initMenu, initMenuMobile, revealNavbar|components/layout/site-header.tsx|HOLD exact trigger geometry / motion|
|preloader|doFlip, startPreviewSequence, forceUnlockScroll|features/preloader/|HOLD|
|three-engine|makeTileMaterial, pickMesh, startExplode|features/scene/|HOLD|
|team|initTeamSwiper, destroyTeamSwiper|features/team/|HOLD|
|testimonials|measureTabs, centerTab, updateActiveTab|features/testimonials/|HOLD|
|media|initFooterVideoLazyLoad, pauseExtraMobileVideos|features/media/|HOLD|
|text-motion|initTextAnimations|features/motion/|HOLD|
|clocks|initTimeDisplay, updateTime; Europe/Madrid, Europe/Belgrade|components/layout/studio-clocks.tsx; hooks/use-current-minute.ts; lib/studio-time.ts|STATIC_EVIDENCE; formatting/placement HOLD|
|marquee|initMobileMarquee, destroyMobileMarquee|features/marquee/|HOLD|
|footer|initFooterAnimation, createAutoSpawner|features/footer/|HOLD|
|scroll|Lenis constructors in case inline scripts|features/scroll/|HOLD|
