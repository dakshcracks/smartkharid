# Research notes (November 2026)

## Platform constraints that shaped the plan
- Medium stopped issuing new API integration tokens (~Jan 2025), so automated posting to Medium isn't possible without breaking its terms. Hence: own site + Medium import with canonical links. [Medium API docs](https://github.com/Medium/medium-api-docs), [StackOne](https://docs.stackone.com/connectors/medium/guides/link-account/integration-token.md)
- Medium disallows AI content made mainly to push affiliate links (it names AI product reviews), limits undisclosed AI writing to network-only distribution, and excludes mostly-AI writing from the Partner Program. [Medium AI policy](https://help.medium.com/hc/en-us/articles/22576852947223), [Paywall eligibility](https://help.medium.com/hc/en-us/articles/31090080813591-Paywalled-content-eligibility)
- Amazon Associates India operating agreement: [affiliate-program.amazon.in](https://affiliate-program.amazon.in/gp/associates/agreement). Pages avoid stating "Amazon prices" and show approximate street prices with a live-price button instead.

## Niche choice
Ten budget categories with heavy Indian search demand and lots of "X vs Y" / "best under ₹N" long-tail queries: TWS earbuds, smartwatches, phones under ₹20k, power banks, student laptops, Bluetooth speakers, air fryers, mixer grinders, action/vlog cameras, headphones. Exact-match "Model A vs Model B" queries are low-competition because big publishers only cover a handful of pairs.

## Spec sources (2026 roundups, cross-checked; figures are brand claims)
- Earbuds: [Gizbot](https://www.gizbot.com/accessories/features/best-tws-earbuds-under-2000-india-2026-top-picks-with-anc-big-batteries-and-real-value-127821.html), [GadgetGyan](https://gadgetgyan.in/best-tws-earbuds-under-2000-india-june-2026/), [TamilTech](https://tamiltech.in/index.php/article/best-tws-earbuds-under-2000-india-february-2026)
- Smartwatches: [Junction Unbox](https://www.junctionunbox.com/smartwatches-under-5000-in-india/), [Technews12](https://technews12.com/best-smartwatch-under-5000-india-2026/)
- Phones: [Cashify <₹20k](https://www.cashify.in/best-mobile-phone-under-20000-in-india), [Cashify <₹15k](https://www.cashify.in/best-mobile-phone-under-15000-in-india), [MySmartPrice](https://www.mysmartprice.com/mobile/pricelist/price-of-mobiles-between-rs-15000-and-rs-20000-in-india.html)
- Power banks: [Geekman](https://www.geekman.in/best-power-bank-20000mah/), [PakkaPick](https://pakkapick.in/electronics/best-power-banks-india-2026)
- Laptops: [BeInCareer](https://beincareer.com/best-laptops-college-students-india-under-50000-2026/), [TechVeritas](https://techveritas.in/best-student-laptops-under-50000-india/)
- Speakers: [CashKaro](https://cashkaro.com/blog/best-bluetooth-speakers-under-3000-in-india/239823), [ReviewSky](https://reviewsky.in/bluetooth-speaker-under-3000/)
- Air fryers: [HomelySmart](https://homelysmart.in/best-air-fryer-in-india-2026-top-picks-compared/), [BestAppliance](https://www.bestappliance.in/air-fryer)
- Mixer grinders: [HouseGyan](https://www.housegyan.com/blog/best-mixer-grinders-in-india), [BestAppliance](https://www.bestappliance.in/mixer-grinders)
- Cameras: [Cyphon](https://cyphon.in/blogs/guides/best-action-camera-for-motovlogging-india), [360TechGuide](https://360techguide.com/action-cameras/best-action-cameras/)

Sources disagreed on some figures. Where they conflicted or were unclear, the catalog leaves the field empty ("Not listed") instead of guessing.

## Traffic channels (researched Nov 2026)

| Channel | Automated? | Why |
|---|---|---|
| IndexNow (Bing, Yandex, Seznam, Naver) | Yes, no account | One POST with a key file hosted on the site. Google doesn't take part. https://www.indexnow.org/en_gb/faq |
| Google Discover large images | Yes | `max-image-preview:large` plus images ≥1200px wide. Google's case study: +332% clicks. https://developers.google.com/search/case-studies/large-images-case-study |
| Google Web Stories | Yes | Still shown in Search and Discover. Dropped from image search and the Discover carousel in 2024. https://developers.google.com/search/docs/guides/enable-web-stories , https://searchengineland.com/google-drops-web-stories-from-image-results-google-discover-carousel-view-and-more-437374 |
| Bluesky | Yes, app password | AT Protocol `createRecord` with an external link-card embed. https://docs.bsky.app/docs/tutorials/creating-a-post |
| Mastodon | Yes, token | `POST /api/v1/statuses`. https://docs.joinmastodon.org/client/authorized/ |
| Threads | Yes, 60-day token | Container, then `threads_publish`. Long-lived tokens last 60 days. https://developers.facebook.com/docs/threads/get-started/long-lived-tokens/ |
| Instagram Reels | Yes, Page token | `media_type=REELS` + public `video_url`. About 100 API posts per 24 h. https://developers.facebook.com/docs/instagram-platform/content-publishing/ |
| Facebook Page Reels | Yes, Page token | Reels Publishing API (start / upload by `file_url` / finish). https://developers.facebook.com/docs/video-api/guides/reels-publishing |
| YouTube Shorts | No | Uploads via the API from unaudited projects are locked to private. https://developers.google.com/youtube/v3/docs/videos/insert |
| X / Twitter | No | Pay-per-use API. Third-party reports put a post with a link at around $0.20. https://docs.x.com/x-api/getting-started/pricing |
| Reddit / Quora | No, on purpose | Self-promotion rules. Manual, genuine answers only. |
