# Publishing Talk Board for free

Google Play is the only store here that costs money (a US$25 one-time registration fee, and personal accounts also need a 12-tester closed test for 14 days). Everything below is free. Facts were checked on 12 December 2026; store rules change, so follow the linked pages.

## 1. Web version (works today, iPhone too)

The `Web version` workflow publishes the page as an installable, offline web app. One-time setup: **Settings > Pages > Source: GitHub Actions**, then re-run the workflow. Families open `https://pranaykrpiyush.github.io/talkboard-aac/` and choose **Add to Home screen** (Android Chrome: Install app; iPhone Safari: Share, Add to Home Screen). The privacy policy is at `/privacy.html` on the same site, so it can be linked from every store.

## 2. Direct APK from GitHub releases

Tag a version (`git tag v0.4 && git push origin v0.4`) and CI publishes a release with `TalkBoard.apk` and these notes. Share `https://github.com/pranaykrpiyush/talkboard-aac/releases/latest`. Add the release signing secrets first (see the README), so updates install over earlier versions.

## 3. Obtainium (no submission needed)

[Obtainium](https://github.com/ImranR98/Obtainium) is a free open-source app that installs and updates apps straight from GitHub releases. Tell users to add the repo URL in Obtainium. This needs a signed release so updates install cleanly.

## 4. IzzyOnDroid

Free repository for open-source apps ([policy](https://izzyondroid.org/docs/general/AppInclusionPolicy/), [how to request](https://izzyondroid.org/contributing/NewAppInclusions/)). Requests are tracked at https://codeberg.org/IzzyOnDroid/repodata/issues (title it `[AppRequest] Talk Board AAC`).

- Needs: an open-source licence (MIT, included), APKs attached to tagged GitHub releases (done), **a real release signature, not debug**, and fastlane metadata (included in `fastlane/`).
- No ads or trackers, and children's apps must have none at all. Talk Board has none and no internet permission.
- **Two things to read before applying.** The policy says WebView-only apps should be web apps instead; Talk Board adds native speech, but a reviewer may still ask. The policy also says it opposes apps generated wholly or partly by AI. Talk Board was built with an AI assistant, so be honest about that when you apply and expect that it may be declined.

## 5. F-Droid

The main open-source store ([policy](https://f-droid.org/docs/Inclusion_Policy/), [quick start](https://f-droid.org/docs/Submitting_to_F-Droid_Quick_Start_Guide/)). F-Droid builds the app from source and signs it with its own key, so your signing key doesn't matter there.

1. Tag the release (`v0.4`).
2. Fork https://gitlab.com/fdroid/fdroiddata.
3. Copy `fdroid/app.talkboard.aac.yml` to `metadata/app.talkboard.aac.yml` in your fork, on a branch named `app.talkboard.aac`.
4. Run `fdroid lint app.talkboard.aac` and `fdroid build -v -l app.talkboard.aac` locally if you can.
5. Open a merge request titled `New App: app.talkboard.aac`.

Possible snags: F-Droid's scanner may object to `gradle/wrapper/gradle-wrapper.jar` (the build metadata supports `scanignore` / `scandelete` if so; I could not confirm their current handling), and it checks that images and symbols have free licences (the board uses emoji; check your platform's emoji font licence if a reviewer asks). The page no longer downloads fonts, which would otherwise have been flagged.

## 6. Other free stores

- **Amazon Appstore:** closed to new Android-phone apps; only Fire tablets and TV remain, and I could not confirm that new submissions are open. Low value.
- **Samsung Galaxy Store:** needs a seller account, and a privacy policy URL; free apps still need commercial-seller registration and business verification, so it is more paperwork than it's worth.
- **Huawei AppGallery:** needs identity verification and a privacy policy URL; I could not confirm it is free.
- **Uptodown, APKPure, OpenAPK:** I could not verify their developer terms.

## Recommended order

1. Add the signing secrets, tag `v0.4`.
2. Turn on GitHub Pages (web version, install link and privacy policy).
3. Share the Obtainium / GitHub release link with the first families and therapists.
4. Apply to F-Droid, and to IzzyOnDroid if you are comfortable with its AI policy.
5. Consider Google Play last, if you decide the US$25 is worth the wider reach.
