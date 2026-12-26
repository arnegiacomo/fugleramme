# CHANGELOG

<!-- version list -->

## v1.3.0 (2026-12-26)

### Bug Fixes

- Accept an address without http:// in the installer
  ([`b36852f`](https://github.com/arnegiacomo/fugleramme/commit/b36852f857f11664d6d8f8dc6515d6e54d95d74c))

- Ask again for a page picture that failed to load
  ([`25f50f2`](https://github.com/arnegiacomo/fugleramme/commit/25f50f2171716b2299b9594c99f0acceaa28cb30))

- Back up the detections before run.sh upgrades BirdNET-Go
  ([`fe1a351`](https://github.com/arnegiacomo/fugleramme/commit/fe1a351b4c200854c57ff23542bc0443ce38c04e))

- Check where admin requests come from
  ([`2338c8b`](https://github.com/arnegiacomo/fugleramme/commit/2338c8bbcbc727ec643b3dad008ba3eb2dae1c9e))

- Include active mat test margin in panel and kiosk state keys
  ([#497](https://github.com/arnegiacomo/fugleramme/pull/497),
  [`b42b326`](https://github.com/arnegiacomo/fugleramme/commit/b42b326e66a6d1c80586475ef7d989c15c981e9e))

- Keep a frame's ports when the installer is run again
  ([`05f441e`](https://github.com/arnegiacomo/fugleramme/commit/05f441e96f2e95fc4a426cc1d14fbba5d3d8e756))

- Keep birds off a border's corner ink, not the whole corner square
  ([`1ee3397`](https://github.com/arnegiacomo/fugleramme/commit/1ee3397ac8ee9ba4c62a138cd52284865c25e94b))

- Keep the birds on the web page during Wi-Fi setup while online
  ([`dd98390`](https://github.com/arnegiacomo/fugleramme/commit/dd98390fd8f9565de0f205dc3704e6f6b560e2fc))

- Keep the copy of the detections from before BirdNET-Go's last upgrade
  ([`981ccc5`](https://github.com/arnegiacomo/fugleramme/commit/981ccc53aaa0f9adecf253d5e6b51ea8e7d5f062))

- Keep working with a mistyped detector address
  ([`634df7d`](https://github.com/arnegiacomo/fugleramme/commit/634df7d658e2cb8d05752d128e88bd635417457e))

- Let the installer keep a BirdNET-Go the frame no longer reads
  ([`37f07b5`](https://github.com/arnegiacomo/fugleramme/commit/37f07b565f060070fd907402eb2e4f9d110158ca))

- Round a border's corners for no more paper than their ink needs
  ([`cc75bd8`](https://github.com/arnegiacomo/fugleramme/commit/cc75bd8577cd88d90d03581e1f07a7020c11a283))

- Say in the installer when the frame keeps reading another BirdNET-Go
  ([`279e81f`](https://github.com/arnegiacomo/fugleramme/commit/279e81f79a749e32800b6569951ba946577f7bcb))

- Start with a mistyped BirdWeather station
  ([`f7e7cca`](https://github.com/arnegiacomo/fugleramme/commit/f7e7cca902d3afb28132e0f7504ba3be1bb54206))

- Start with a settings file that is not UTF-8, found by @erendrake in #299
  ([`ec2deea`](https://github.com/arnegiacomo/fugleramme/commit/ec2deead98269d771264419a3d59632f067c4eff))

- Start with the default when a number in settings.json is too large
  ([`897f237`](https://github.com/arnegiacomo/fugleramme/commit/897f23777097180b72c30d6e033d450bac6ee300))

- Wait once, not once per question, for a detector that never answers
  ([`af66b2e`](https://github.com/arnegiacomo/fugleramme/commit/af66b2e6f31436fb397c56add3f034652988aa7b))

- **render**: #487 dither green artwork against the green ink
  ([#496](https://github.com/arnegiacomo/fugleramme/pull/496),
  [`40e80dd`](https://github.com/arnegiacomo/fugleramme/commit/40e80dd17f94fbcbd2ef156444bd713b1e54113a))

- **render**: #487 keep faintly green greys on the plain dither
  ([#496](https://github.com/arnegiacomo/fugleramme/pull/496),
  [`40e80dd`](https://github.com/arnegiacomo/fugleramme/commit/40e80dd17f94fbcbd2ef156444bd713b1e54113a))

- **render**: Keep the outlines of white birds on small pages
  ([`c642c7f`](https://github.com/arnegiacomo/fugleramme/commit/c642c7f1e21e287087a0afd96f9c029fed5f3ae2))

### Chores

- Add review rules for Greptile and agents
  ([`691cfce`](https://github.com/arnegiacomo/fugleramme/commit/691cfce660c8aef72f08a2078b1a114bb660f1bd))

- Add tools/hitboxes.py to draw the packer's footprints over the preview
  ([`a8cf822`](https://github.com/arnegiacomo/fugleramme/commit/a8cf822908e262985dff9958e1e0e5fe79b5aa5b))

- Attach the classic artwork as a zip to every release
  ([`b6457a0`](https://github.com/arnegiacomo/fugleramme/commit/b6457a01950bf0a324e8b0b1f57757dd0ecd0236))

- Test the installer in CI
  ([`45286ab`](https://github.com/arnegiacomo/fugleramme/commit/45286aba69b1dcfed82bc87122bd4bc9a49968b7))

- **assets**: #193 add Furnarius rufus ([#499](https://github.com/arnegiacomo/fugleramme/pull/499),
  [`b10d04d`](https://github.com/arnegiacomo/fugleramme/commit/b10d04de392a25df57e9271f35ca9cb2fedb32b5))

- **assets**: Add 14 perches for the regions with few
  ([`5540dbc`](https://github.com/arnegiacomo/fugleramme/commit/5540dbce5a4ee45ca19afc2c35243e3f1385668a))

- **assets**: Add 25 Australian birds
  ([`2b9d909`](https://github.com/arnegiacomo/fugleramme/commit/2b9d909b6ae671e132dbae7c3f0fe228184bccbd))

- **assets**: Add 25 Australian birds
  ([`b2e90e8`](https://github.com/arnegiacomo/fugleramme/commit/b2e90e83972dcb2b18538237ac8b7c83f2b4cc50))

- **assets**: Add 4 South African birds ([#505](https://github.com/arnegiacomo/fugleramme/pull/505),
  [`7624a0b`](https://github.com/arnegiacomo/fugleramme/commit/7624a0bf92cc00fd302648ef1d0b13ff6f6e6216))

- **assets**: Add 4 South African birds ([#494](https://github.com/arnegiacomo/fugleramme/pull/494),
  [`26365e2`](https://github.com/arnegiacomo/fugleramme/commit/26365e284de810a883e5dc60d229a40620f5ab74))

- **assets**: Add Melozone aberti ([#492](https://github.com/arnegiacomo/fugleramme/pull/492),
  [`84307d7`](https://github.com/arnegiacomo/fugleramme/commit/84307d762bd59b6206449bcab8261cb10cb9d09b))

- **assets**: Add Southern House Wren ([#506](https://github.com/arnegiacomo/fugleramme/pull/506),
  [`9a30079`](https://github.com/arnegiacomo/fugleramme/commit/9a300790ab8f69628c85771a7807d352a1764edd))

- **assets**: Write artwork sources by name in the manifests
  ([`b2af2a2`](https://github.com/arnegiacomo/fugleramme/commit/b2af2a21b38dcaaf4777d6e0019d46c28c57a272))

- **tools**: Keep accented names intact when adding a border
  ([`ec8bd65`](https://github.com/arnegiacomo/fugleramme/commit/ec8bd65c733cc72a297200992df4c6c77cf5c200))

- **tools**: Keep accented names intact when writing the manifest
  ([#500](https://github.com/arnegiacomo/fugleramme/pull/500),
  [`fbd9136`](https://github.com/arnegiacomo/fugleramme/commit/fbd9136db02c1ead99e558324ba0d45d1086d50d))

- **tools**: Test the manifest encoding as Windows reads it
  ([#500](https://github.com/arnegiacomo/fugleramme/pull/500),
  [`fbd9136`](https://github.com/arnegiacomo/fugleramme/commit/fbd9136db02c1ead99e558324ba0d45d1086d50d))

### Documentation

- Correct and extend the agent files
  ([`cd4e4df`](https://github.com/arnegiacomo/fugleramme/commit/cd4e4dfb5d18458ac8f44ff107be184ca2350cfc))

- Correct the manual and fill in what people ask about
  ([`e3cfd2c`](https://github.com/arnegiacomo/fugleramme/commit/e3cfd2c9ade5b86e9c7164c1fbdfc4b354d609d8))

- Fix the update by hand, and the pi-test sudo rule
  ([`0b6bd01`](https://github.com/arnegiacomo/fugleramme/commit/0b6bd01ab3c2ff488b1ec425731dd7ce3f8479bf))

- Say that an update by hand leaves BirdNET-Go as it is
  ([`122f69c`](https://github.com/arnegiacomo/fugleramme/commit/122f69c4c0852d7f1d772eef417a257ae20357a9))

- Say to fix a broken settings file before the next save
  ([`c486be4`](https://github.com/arnegiacomo/fugleramme/commit/c486be434df43fd8518558c033480a94e8704c55))

- Show the 7.3" insert with a Pi 3A+ beside the Pi 5
  ([`180dbab`](https://github.com/arnegiacomo/fugleramme/commit/180dbabbd5fa6c7c440f712b65fd53bab11441f4))

- Update the contributing guide and the forms
  ([`dc633f1`](https://github.com/arnegiacomo/fugleramme/commit/dc633f1270da645c813fc15009b1ef147e54c075))

- **showcase**: Add a frame in Engadine, shared by @suranyami in #146
  ([`aa4fdfe`](https://github.com/arnegiacomo/fugleramme/commit/aa4fdfe4c8e4ee6513c71837eef4ab3d82937791))

### Features

- #490 add /collage.json, and new and credit for each bird
  ([`37ba5c5`](https://github.com/arnegiacomo/fugleramme/commit/37ba5c533899a116c02a09b8676fa2f1f48be1c1))

- #490 credit the perch and border in /frame.json and /collage.json
  ([`d3056f5`](https://github.com/arnegiacomo/fugleramme/commit/d3056f58ccdb8c7ac154792403f56d753bf5a12e))

- #490 number the birds without listing their names
  ([`0d54773`](https://github.com/arnegiacomo/fugleramme/commit/0d547733b4a2d2b84a1db2fa7cba45162485cecc))

- #490 serve the birds on the page as JSON
  ([#493](https://github.com/arnegiacomo/fugleramme/pull/493),
  [`2ea584f`](https://github.com/arnegiacomo/fugleramme/commit/2ea584f074946eeb3d4f8b53a1962d20c110e13a))

- **render**: #463 let a style draw its images without the paper halo
  ([`f858b55`](https://github.com/arnegiacomo/fugleramme/commit/f858b55f3a52a62c2d6dd72ba91ce4790e72daf9))


## v1.2.0 (2026-12-20)

### Bug Fixes

- #484 keep unfinished crossfades from stacking side by side
  ([#485](https://github.com/arnegiacomo/fugleramme/pull/485),
  [`59c8d76`](https://github.com/arnegiacomo/fugleramme/commit/59c8d76fbd733b62f9fe562c298d3ae5ccb578d7))

- Fade the foot of the admin's species list when it runs past the window
  ([`9f6c6bb`](https://github.com/arnegiacomo/fugleramme/commit/9f6c6bb491f6d533826e881ada82f83fef55b842))

- Keep the font licence in the title font subset
  ([`b9dd33e`](https://github.com/arnegiacomo/fugleramme/commit/b9dd33e9c6c7758e517a5145cf406bca0a9fb9ef))

- Send the saved BirdNET-Go password only to the address it was saved with
  ([`706eb3d`](https://github.com/arnegiacomo/fugleramme/commit/706eb3dd89e1c6f32525ab1ca11e528e9294353b))

### Chores

- Ask whether the gift picture shows the birds' names
  ([`c32ca35`](https://github.com/arnegiacomo/fugleramme/commit/c32ca355ab6eb31f025a96ac765f9a79a527a8d0))

- **assets**: #477 add Collared Sunbird
  ([`409ba79`](https://github.com/arnegiacomo/fugleramme/commit/409ba792e6ad9a9f9cabda4d13daaa8bcf6d2a08))

- **assets**: Add 10 Australian birds
  ([`c7cd652`](https://github.com/arnegiacomo/fugleramme/commit/c7cd652c8fbb7fec918a8f8bc4c7c8f2c1f1242f))

- **assets**: Add 10 Australian birds
  ([`eb194e6`](https://github.com/arnegiacomo/fugleramme/commit/eb194e6c0b9fae505effe7dccac98785d88b0db8))

- **assets**: Add 10 Australian birds
  ([`cc03d82`](https://github.com/arnegiacomo/fugleramme/commit/cc03d82a226db721022f9777ca3ffcd45e644d77))

- **assets**: Add 10 Australian birds
  ([`ba2b980`](https://github.com/arnegiacomo/fugleramme/commit/ba2b980d105be4831ccb2cd26d40070ae0f4fb8e))

- **assets**: Add 5 South African birds ([#483](https://github.com/arnegiacomo/fugleramme/pull/483),
  [`87f197e`](https://github.com/arnegiacomo/fugleramme/commit/87f197e979470c37c6247b89c122cf71d49bbc20))

- **assets**: Add 5 South African birds ([#480](https://github.com/arnegiacomo/fugleramme/pull/480),
  [`304f4a4`](https://github.com/arnegiacomo/fugleramme/commit/304f4a4e09bd32d94abd9670541641e7c90e1a4c))

- **assets**: Recut 20 plates
  ([`273be35`](https://github.com/arnegiacomo/fugleramme/commit/273be35756741e382771d695cd0d3b03db69ab1d))

- **assets**: Refile a von Wright ringed plover filed as a roller
  ([`7b674c1`](https://github.com/arnegiacomo/fugleramme/commit/7b674c1226826b762ea22af6a311b9c23ecbc1f2))

- **deps-dev**: Bump ruff from 0.17.6 to 0.17.7 in the python group
  ([#486](https://github.com/arnegiacomo/fugleramme/pull/486),
  [`909ea67`](https://github.com/arnegiacomo/fugleramme/commit/909ea671bff3229e35a4825c04781c79485a44eb))

### Documentation

- Link the supported hardware and give the Pi Zero 2 W's render times
  ([`771efe1`](https://github.com/arnegiacomo/fugleramme/commit/771efe1e714c08c56c78527747afcbbb89133c92))

- List supported hardware and fold the detail on the hardware page
  ([`895bf61`](https://github.com/arnegiacomo/fugleramme/commit/895bf61f46f962543c2143e5a6ec97bf4916cb8c))

- Promise /collage.png to clients for colour screens
  ([`923d44e`](https://github.com/arnegiacomo/fugleramme/commit/923d44e2ca6a88ebac340375cc232e8ce4f97191))

### Features

- Add borders round the page
  ([`8fd175e`](https://github.com/arnegiacomo/fugleramme/commit/8fd175efef356baed90b3581451e903432f5a7fe))


## v1.1.0 (2026-12-15)

### Bug Fixes

- #447 stop the usb gadget step looping on a 3A+
  ([`a8dfe22`](https://github.com/arnegiacomo/fugleramme/commit/a8dfe22d19fd7f37db0924e215ebdd7c894ee1c4))

- #457 accept the birds only BirdNET+ v3.0 and Perch v2 name
  ([`f97950c`](https://github.com/arnegiacomo/fugleramme/commit/f97950cfd37d653576a13056c38a81504fe1f239))

- #478 add a 1200x1600 size for 13.3" external panels that take portrait images
  ([`987d239`](https://github.com/arnegiacomo/fugleramme/commit/987d23941f8f844d88212349ad5b62e2dba68924))

- Keep the info panel and the collage clear of a phone browser's toolbar
  ([`c7b0cc8`](https://github.com/arnegiacomo/fugleramme/commit/c7b0cc8d414b4a34d4f0e72c503aac66d253e0fa))

- Read a settings edit that shares the last save's mtime
  ([#443](https://github.com/arnegiacomo/fugleramme/pull/443),
  [`2ef770c`](https://github.com/arnegiacomo/fugleramme/commit/2ef770cf7e86f30f75cbeed9891fd13cacdf75a3))

- Update Dockerfile ([#479](https://github.com/arnegiacomo/fugleramme/pull/479),
  [`cd5e543`](https://github.com/arnegiacomo/fugleramme/commit/cd5e5439b5afbbb4d44dd7ff8b01ce71b332d746))

- **render**: Deepen the faint lines in white plumage on the panel
  ([`56a082e`](https://github.com/arnegiacomo/fugleramme/commit/56a082e758c7d51724d5f8ce90bafab285dd4e41))

### Chores

- #457 fill the body masses AVONET lacks from BIRDBASE
  ([`41b5e30`](https://github.com/arnegiacomo/fugleramme/commit/41b5e307e18d750f35d88b3f66f2bafa60f5239c))

- Drop the 0.x release settings
  ([`9d86888`](https://github.com/arnegiacomo/fugleramme/commit/9d86888be7eaa9ad6d2822dc6f2fdbed0df08fb2))

- Keep the image's layer digests from one release to the next
  ([`090aae3`](https://github.com/arnegiacomo/fugleramme/commit/090aae3cb9b9154910931738d954eb56b14caaeb))

- Preview added perches on pull requests
  ([#472](https://github.com/arnegiacomo/fugleramme/pull/472),
  [`426c57c`](https://github.com/arnegiacomo/fugleramme/commit/426c57c8f6ed71182be44bfaa59147cbbf8fc691))

- **assets**: #379 add three Central Texas birds
  ([#461](https://github.com/arnegiacomo/fugleramme/pull/461),
  [`4d7916e`](https://github.com/arnegiacomo/fugleramme/commit/4d7916ec1882fc0e236772054e7b364e44fb96a6))

- **assets**: #398 extend the greenish warbler's perch and tidy both warbler cuts
  ([#446](https://github.com/arnegiacomo/fugleramme/pull/446),
  [`33ac632`](https://github.com/arnegiacomo/fugleramme/commit/33ac6323da8932cb1812f9478dd1702076b29a69))

- **assets**: #398 split the warbler and partridge plates
  ([#446](https://github.com/arnegiacomo/fugleramme/pull/446),
  [`33ac632`](https://github.com/arnegiacomo/fugleramme/commit/33ac6323da8932cb1812f9478dd1702076b29a69))

- **assets**: #398 split the warbler and partridge plates and document multi-species rules
  ([#446](https://github.com/arnegiacomo/fugleramme/pull/446),
  [`33ac632`](https://github.com/arnegiacomo/fugleramme/commit/33ac6323da8932cb1812f9478dd1702076b29a69))

- **assets**: #406 add 17 birds for Sydney and Newcastle
  ([`3d4583f`](https://github.com/arnegiacomo/fugleramme/commit/3d4583f7f43b8c1265b4ee829576882a48873bb1))

- **assets**: #426 add six Australian birds
  ([#431](https://github.com/arnegiacomo/fugleramme/pull/431),
  [`f0cdc25`](https://github.com/arnegiacomo/fugleramme/commit/f0cdc259ce66787e46168592d62aef0720aa9879))

- **assets**: #432 add four idle perches for Africa and Asia
  ([#471](https://github.com/arnegiacomo/fugleramme/pull/471),
  [`47a035d`](https://github.com/arnegiacomo/fugleramme/commit/47a035db2cd529a9dad17d131fd4de6822ad4f28))

- **assets**: #432 add three Oceania perches
  ([#459](https://github.com/arnegiacomo/fugleramme/pull/459),
  [`abc714f`](https://github.com/arnegiacomo/fugleramme/commit/abc714f672907c7f7f78753cce922a03317fbb74))

- **assets**: #437 record a pose for every bird plate
  ([#453](https://github.com/arnegiacomo/fugleramme/pull/453),
  [`bf6933d`](https://github.com/arnegiacomo/fugleramme/commit/bf6933d7d41635911fb37e2f3e27253812d9618b))

- **assets**: #437 record a pose for the three Central Texas birds
  ([`daa6e8e`](https://github.com/arnegiacomo/fugleramme/commit/daa6e8e6ff673010502d70cdcc4b7d533e130711))

- **assets**: #440 add 10 birds for western Canada
  ([`2842a7b`](https://github.com/arnegiacomo/fugleramme/commit/2842a7b8304081a68eed0562a37bbf669314772f))

- **assets**: #441 add five California birds
  ([`28073eb`](https://github.com/arnegiacomo/fugleramme/commit/28073ebf40654e6d69ccd5eb7a2d5f57ea6f7499))

- **assets**: #444 add four birds for Quebec
  ([`ff62cdb`](https://github.com/arnegiacomo/fugleramme/commit/ff62cdba3a1ed325f808fc769d663fe28604281c))

- **assets**: #445 add five birds for New Zealand
  ([`47c4e0a`](https://github.com/arnegiacomo/fugleramme/commit/47c4e0a4541afddbc51fedf7e398bb1aad8e0957))

- **assets**: #445 add nine birds for New Zealand
  ([`fa886d8`](https://github.com/arnegiacomo/fugleramme/commit/fa886d8520ef70804c3f746f7dd1ec2fbac2c1f0))

- **assets**: #448 add 2 birds for Louisiana
  ([`3946a35`](https://github.com/arnegiacomo/fugleramme/commit/3946a354956ab8b3058cdd59bc51da18fc2dbeb5))

- **assets**: #448 restore the throat on the female Dickcissel
  ([`7831c05`](https://github.com/arnegiacomo/fugleramme/commit/7831c05ed6ca33bc42a86e453dacb20846cba2c3))

- **assets**: #451 add 전 to the CJK subset for babel 2.19's Korean AM
  ([#451](https://github.com/arnegiacomo/fugleramme/pull/451),
  [`6d77e8c`](https://github.com/arnegiacomo/fugleramme/commit/6d77e8c7f4ef02a08157ea1af40c01a2eccc62aa))

- **assets**: #457 add plates for 5 birds that BirdNET+ v3.0 and Perch v2 report under a new name
  ([`85b4feb`](https://github.com/arnegiacomo/fugleramme/commit/85b4feb677b74220ff30b03e46d1f045cbcd3878))

- **assets**: #457 add Tyto furcata
  ([`5fc452e`](https://github.com/arnegiacomo/fugleramme/commit/5fc452e707cbec5917851fa609ff2bb4bed53ad6))

- **assets**: #457 split the Audubon herring gull plate into its two birds
  ([`4a7779d`](https://github.com/arnegiacomo/fugleramme/commit/4a7779d07ca4d430b57b067069ac55f7b72ce317))

- **assets**: Add 10 Australian birds
  ([`893ae9e`](https://github.com/arnegiacomo/fugleramme/commit/893ae9e3aaad13fd3d5c062d5a19e94ee1753849))

- **assets**: Add 10 Australian birds
  ([`69cefd5`](https://github.com/arnegiacomo/fugleramme/commit/69cefd5b457136771545f75d56337d3e0a589591))

- **assets**: Add 6 South African birds ([#476](https://github.com/arnegiacomo/fugleramme/pull/476),
  [`7e24141`](https://github.com/arnegiacomo/fugleramme/commit/7e2414179ac845d5f3b8faa6a0600b6e27b12c6e))

- **assets**: Add 9 Australian birds
  ([`c3faad9`](https://github.com/arnegiacomo/fugleramme/commit/c3faad9cf7bce5426bb411ce9c8919d9fe0f558c))

- **assets**: Add Audubon and Fuertes Prairie Warbler variants
  ([#436](https://github.com/arnegiacomo/fugleramme/pull/436),
  [`9d84642`](https://github.com/arnegiacomo/fugleramme/commit/9d8464290c81d8a2e9c179caf648d7da7fee9796))

- **assets**: Add Canyon Towhee artwork ([#470](https://github.com/arnegiacomo/fugleramme/pull/470),
  [`c53a8d9`](https://github.com/arnegiacomo/fugleramme/commit/c53a8d97832851765306b5f6ec26ab5616f5b47f))

- **assets**: Add Caracara plancus (Crested Caracara) classic artwork
  ([#465](https://github.com/arnegiacomo/fugleramme/pull/465),
  [`5f3937f`](https://github.com/arnegiacomo/fugleramme/commit/5f3937f15f3ed9e2f3bff561c85fc81fb2360a3b))

- **assets**: Add Columbina passerina ([#469](https://github.com/arnegiacomo/fugleramme/pull/469),
  [`2438009`](https://github.com/arnegiacomo/fugleramme/commit/243800944a0699ce8cea0ac2adb4a63e11cb112b))

- **assets**: Add five Australian birds ([#455](https://github.com/arnegiacomo/fugleramme/pull/455),
  [`dd147ca`](https://github.com/arnegiacomo/fugleramme/commit/dd147ca2e76f78c8e4579a347432b392cff1d4f9))

- **assets**: Add four western North American birds
  ([#435](https://github.com/arnegiacomo/fugleramme/pull/435),
  [`88ba4f2`](https://github.com/arnegiacomo/fugleramme/commit/88ba4f2f62a42aca9dec0db6ec8ada2f0bc2040b))

- **assets**: Add Lanius collaris, Motacilla capensis and Prinia subflava
  ([#474](https://github.com/arnegiacomo/fugleramme/pull/474),
  [`7f5e73e`](https://github.com/arnegiacomo/fugleramme/commit/7f5e73e8a225128c9572aa8e820395881d26473a))

- **assets**: Add Limnodromus scolopaceus
  ([#454](https://github.com/arnegiacomo/fugleramme/pull/454),
  [`c5d6f6e`](https://github.com/arnegiacomo/fugleramme/commit/c5d6f6ee5a3b2c8a907aee61222f85b0ec3c63ac))

- **assets**: Add Mississippi Kite (Ictinia mississippiensis)
  ([#468](https://github.com/arnegiacomo/fugleramme/pull/468),
  [`adc3bc1`](https://github.com/arnegiacomo/fugleramme/commit/adc3bc171c786878cb8cb0fe73dc5e29fd363de1))

- **assets**: Add Scott's Oriole (Icterus parisorum)
  ([#467](https://github.com/arnegiacomo/fugleramme/pull/467),
  [`ed02112`](https://github.com/arnegiacomo/fugleramme/commit/ed02112aa4cc1db8cab383da389b815eb0da5a28))

- **assets**: Add Vermilion Flycatcher (Pyrocephalus rubinus) classic artwork
  ([#475](https://github.com/arnegiacomo/fugleramme/pull/475),
  [`b3dbfd0`](https://github.com/arnegiacomo/fugleramme/commit/b3dbfd04373f39f7e67abbee666b0540fb127701))

- **deps**: Bump inky from 2.7.0 to 2.7.1 in the python group
  ([#464](https://github.com/arnegiacomo/fugleramme/pull/464),
  [`8b7588c`](https://github.com/arnegiacomo/fugleramme/commit/8b7588c3d90928c07ebc1541808f8a8fcd30508f))

- **deps**: Bump the python group with 3 updates
  ([#451](https://github.com/arnegiacomo/fugleramme/pull/451),
  [`6d77e8c`](https://github.com/arnegiacomo/fugleramme/commit/6d77e8c7f4ef02a08157ea1af40c01a2eccc62aa))

### Documentation

- #398 clarify plant and background removal
  ([`e258b1e`](https://github.com/arnegiacomo/fugleramme/commit/e258b1ef46fee3a1fcc7d463cd30f31865960358))

- #398 one species per image ([#446](https://github.com/arnegiacomo/fugleramme/pull/446),
  [`33ac632`](https://github.com/arnegiacomo/fugleramme/commit/33ac6323da8932cb1812f9478dd1702076b29a69))

- #457 fix the species map's GBIF paging and refetch it
  ([`4604328`](https://github.com/arnegiacomo/fugleramme/commit/46043287a080fa308f8308ae3c01e99a44752de7))

- Add showcase figure for Port Pirie, Australia
  ([#438](https://github.com/arnegiacomo/fugleramme/pull/438),
  [`09c1fc5`](https://github.com/arnegiacomo/fugleramme/commit/09c1fc513ecfd078f61fad43dee66aa223cbbe08))

- Hide showcase frames whose collage fails to load
  ([`b3e7520`](https://github.com/arnegiacomo/fugleramme/commit/b3e7520fbf169c9ab978d5721ac09d0289dab3f4))

- Link to Fugle and clients near the top of the README
  ([`65eb6ca`](https://github.com/arnegiacomo/fugleramme/commit/65eb6ca29021a41a0232ec3329ab5f57237bfda1))

### Features

- #433 add region filtering and extra picks for idle perches
  ([#434](https://github.com/arnegiacomo/fugleramme/pull/434),
  [`ce13c66`](https://github.com/arnegiacomo/fugleramme/commit/ce13c661d493b978586cb9426570fa749aa09adc))

- Add detector polling, and download less from the detector
  ([#452](https://github.com/arnegiacomo/fugleramme/pull/452),
  [`39ef59c`](https://github.com/arnegiacomo/fugleramme/commit/39ef59c6b652eb37d6e07a785f64a43f6742a8b9))


## v1.0.0 (2026-12-02)

### Documentation

- Update the plate counts and where coverage is best
  ([`0224c69`](https://github.com/arnegiacomo/fugleramme/commit/0224c69398602196c72f1d10ba4d8c92f68c1cf4))


## v0.34.0 (2026-12-01)

### Chores

- **assets**: #406 add Acanthorhynchus tenuirostris, Aegotheles cristatus, Leucosarcia melanoleuca,
  Menura novaehollandiae and Zosterops lateralis
  ([#410](https://github.com/arnegiacomo/fugleramme/pull/410),
  [`64705d0`](https://github.com/arnegiacomo/fugleramme/commit/64705d01a907a36a5c3b87e0a22f9bdc278a71d9))

- **assets**: #406 add Callocephalon fimbriatum, Dicrurus bracteatus, Geopelia placida, Malurus
  lamberti and Sericornis frontalis ([#416](https://github.com/arnegiacomo/fugleramme/pull/416),
  [`fa2f6bf`](https://github.com/arnegiacomo/fugleramme/commit/fa2f6bf5c6307276d63cae8fdee6a100518dcce9))

- **assets**: #406 add Eurystomus orientalis, Pardalotus striatus, Poodytes gramineus, Rhipidura
  rufifrons and Tachyspiza cirrocephala ([#412](https://github.com/arnegiacomo/fugleramme/pull/412),
  [`a7848e0`](https://github.com/arnegiacomo/fugleramme/commit/a7848e0d9e673a06c4465ec304b7ee3e5147281e))

- **assets**: #406 add five Australian birds
  ([#407](https://github.com/arnegiacomo/fugleramme/pull/407),
  [`105adfc`](https://github.com/arnegiacomo/fugleramme/commit/105adfcf6532da4ebfaab338f2b6cfe0f1b863c0))

- **assets**: #418 add four Australian birds
  ([#421](https://github.com/arnegiacomo/fugleramme/pull/421),
  [`48e4cb3`](https://github.com/arnegiacomo/fugleramme/commit/48e4cb3ccc469835cee9d85ad21d329b872889cc))

- **assets**: #423 add four Australian birds
  ([#424](https://github.com/arnegiacomo/fugleramme/pull/424),
  [`215fb57`](https://github.com/arnegiacomo/fugleramme/commit/215fb5746314b54e628aadb5302d020f932a3d49))

- **assets**: #427 add five Australian birds
  ([#428](https://github.com/arnegiacomo/fugleramme/pull/428),
  [`d91ad0c`](https://github.com/arnegiacomo/fugleramme/commit/d91ad0c9225c863418692494909c68c391ee1838))

- **assets**: Add a second New Holland Honeyeater
  ([#422](https://github.com/arnegiacomo/fugleramme/pull/422),
  [`4a24d55`](https://github.com/arnegiacomo/fugleramme/commit/4a24d55dd5ea30842422d85e9b5d94a0bbd240de))

- **assets**: Add five Australian birds ([#430](https://github.com/arnegiacomo/fugleramme/pull/430),
  [`caf2c36`](https://github.com/arnegiacomo/fugleramme/commit/caf2c362ac7138ff7ef73febdd8453289fb772ac))

- **assets**: Add five South Australian birds
  ([#419](https://github.com/arnegiacomo/fugleramme/pull/419),
  [`697fbc9`](https://github.com/arnegiacomo/fugleramme/commit/697fbc941ea536de6632c5e62c154261e1bfb09a))

- **assets**: Add two South Australian bird plates
  ([#425](https://github.com/arnegiacomo/fugleramme/pull/425),
  [`fe9457f`](https://github.com/arnegiacomo/fugleramme/commit/fe9457f2d67323ad0eabc77e8a2596d7456e897b))

- **deps-dev**: Bump ruff from 0.17.4 to 0.17.5 in the python group
  ([#408](https://github.com/arnegiacomo/fugleramme/pull/408),
  [`0e24acc`](https://github.com/arnegiacomo/fugleramme/commit/0e24acc5032e47283e238c665121cdf8e9099a1f))

- **deps-dev**: Bump the python group with 2 updates
  ([#417](https://github.com/arnegiacomo/fugleramme/pull/417),
  [`a47dd23`](https://github.com/arnegiacomo/fugleramme/commit/a47dd232c2e29d0608ceeaf7366825a7bcb167be))

- **detector**: Let BirdNET-Go resolve .local names for RTSP sources
  ([#409](https://github.com/arnegiacomo/fugleramme/pull/409),
  [`a373966`](https://github.com/arnegiacomo/fugleramme/commit/a3739660e7d8a7f812583df1cabbcdc5f63c3fb1))

- **detector**: Pin BirdNET-Go 20261122
  ([`8231e70`](https://github.com/arnegiacomo/fugleramme/commit/8231e70ca2e0e244af3f52b3b424078b026d6bd0))

### Continuous Integration

- Allow a major release, chosen by hand
  ([`e86c078`](https://github.com/arnegiacomo/fugleramme/commit/e86c07831d0be6ddceef8422e88814c7df7a8e08))

### Features

- #399 send the frame's local time to external panel clients
  ([`dc0d79d`](https://github.com/arnegiacomo/fugleramme/commit/dc0d79d83e913bac82daf8d1f55187e3de1dddad))

- #399 send the rotation to external panel clients
  ([`2072771`](https://github.com/arnegiacomo/fugleramme/commit/207277150713ecb2837fedde288e24ae61643112))

- #411 set a second language smaller than the name
  ([#413](https://github.com/arnegiacomo/fugleramme/pull/413),
  [`affa183`](https://github.com/arnegiacomo/fugleramme/commit/affa183b1fa229fd0f1cd56dd7c1b599e2f4eab9))

- Add an info panel to the web page
  ([`2dfdb70`](https://github.com/arnegiacomo/fugleramme/commit/2dfdb705924e01079a8e7081d299eb28f7de6588))

- Allow placing the numbered key on the other side
  ([#420](https://github.com/arnegiacomo/fugleramme/pull/420),
  [`461d777`](https://github.com/arnegiacomo/fugleramme/commit/461d777d1e55be4af0f23c8f5313d87d848601e4))

- Support BigMe F7 Pro 7,5" external panels
  ([#415](https://github.com/arnegiacomo/fugleramme/pull/415),
  [`3c1e76c`](https://github.com/arnegiacomo/fugleramme/commit/3c1e76cf2adac6158ee053b6b6244190086f74eb))


## v0.33.0 (2026-11-21)

### Bug Fixes

- #308 wrap the inline install command and quiet fontTools' log
  ([`d9d7922`](https://github.com/arnegiacomo/fugleramme/commit/d9d79223fb7c6b214cf885f2f9836f8abf99f28c))

- #396 hand freed render memory back to the system
  ([`62948ee`](https://github.com/arnegiacomo/fugleramme/commit/62948eede03fed1a455a3cc27829f20229d7dec9))

### Chores

- **assets**: #33 add 11 North American birds and 5 variants
  ([`a239324`](https://github.com/arnegiacomo/fugleramme/commit/a2393245868be62a90199a06896c040b425f0733))

- **assets**: #33 add 14 North American birds and 2 variants
  ([`3cd54f4`](https://github.com/arnegiacomo/fugleramme/commit/3cd54f4cf457153cd4681321c1c1155a1ed97998))

- **assets**: #33 add 3 North American birds
  ([`c727571`](https://github.com/arnegiacomo/fugleramme/commit/c727571a463eb0ee5550235820394264b358e206))

- **assets**: #33 add 5 North American birds
  ([`86739cc`](https://github.com/arnegiacomo/fugleramme/commit/86739cc5c6174b68ba3dd92691e9f3bb586c6f36))

- **assets**: #33 add 6 North American birds and 7 variants
  ([`383dfb5`](https://github.com/arnegiacomo/fugleramme/commit/383dfb5746ddd562e767f2a053c125b3c515756b))

- **assets**: #33 add 7 North American birds and 7 variants
  ([`b43bef8`](https://github.com/arnegiacomo/fugleramme/commit/b43bef829a84fa0b7a4107a6f6c5f1a7357a5329))

- **assets**: #33 add Larus occidentalis
  ([#395](https://github.com/arnegiacomo/fugleramme/pull/395),
  [`2e7f5c3`](https://github.com/arnegiacomo/fugleramme/commit/2e7f5c34583019bec7aaa7b3593d39150fd564f5))

- **assets**: Add 4 Thai birds ([#383](https://github.com/arnegiacomo/fugleramme/pull/383),
  [`9048294`](https://github.com/arnegiacomo/fugleramme/commit/9048294349904b52e80142d38a28c701c27612c2))

- **assets**: Add Eopsaltria australis, Macropygia phasianella and Phaps chalcoptera
  ([#402](https://github.com/arnegiacomo/fugleramme/pull/402),
  [`3b462ae`](https://github.com/arnegiacomo/fugleramme/commit/3b462aee4de750137c202be969001ce0f46deed4))

- **assets**: Add Philemon corniculatus ([#400](https://github.com/arnegiacomo/fugleramme/pull/400),
  [`b8215a0`](https://github.com/arnegiacomo/fugleramme/commit/b8215a0d807d96aada2270a68aa26ce0b599333b))

- **assets**: Add Porphyrio melanotus, Psophodes olivaceus and Strepera versicolor
  ([#405](https://github.com/arnegiacomo/fugleramme/pull/405),
  [`142bbc9`](https://github.com/arnegiacomo/fugleramme/commit/142bbc98652b0b264fab88420659ccd8c1082f07))

- **assets**: Use the cleaner Gould cut for Alectoris barbara
  ([`9df2854`](https://github.com/arnegiacomo/fugleramme/commit/9df2854d004ad7f8c5535e1b8ff1f3988fe968e1))

- **deps**: Bump docker/login-action from 3 to 4 in the actions group
  ([#391](https://github.com/arnegiacomo/fugleramme/pull/391),
  [`1a644a2`](https://github.com/arnegiacomo/fugleramme/commit/1a644a25357a9afe89e70fd865e79d2785a36d8e))

- **deps**: Bump the python group with 3 updates
  ([#392](https://github.com/arnegiacomo/fugleramme/pull/392),
  [`89b2f56`](https://github.com/arnegiacomo/fugleramme/commit/89b2f569e515e2d3fb25a4c17cf62747ee56fbb3))

### Continuous Integration

- Check that showcased frames ask for a sign-in
  ([`3f38c7b`](https://github.com/arnegiacomo/fugleramme/commit/3f38c7b6a28e95f0da0a4503acf7fd638d0416d1))

### Documentation

- Add a breadcrumb for the clients repo
  ([`28b2256`](https://github.com/arnegiacomo/fugleramme/commit/28b22560aae2395c85e10f1b1deff3fa2cf2f0fa))

- Name both XIAO boards in the screens diagram
  ([`5b9db6e`](https://github.com/arnegiacomo/fugleramme/commit/5b9db6e50a460ce1badf95fc85a14fc41cdbd158))

- Say to set an admin password before sharing a frame
  ([`9996d72`](https://github.com/arnegiacomo/fugleramme/commit/9996d725003408656765bc42ce326fe6f309150e))

- **clients**: Add photo of Spectra 6 13.3" display to screens.md
  ([#393](https://github.com/arnegiacomo/fugleramme/pull/393),
  [`d08fdd3`](https://github.com/arnegiacomo/fugleramme/commit/d08fdd3dcaba08b55c802e42d35eace8471e1f0d))

### Features

- #355 wrap a frame as a gift ([#369](https://github.com/arnegiacomo/fugleramme/pull/369),
  [`883431a`](https://github.com/arnegiacomo/fugleramme/commit/883431ad99377ab966ea8f96cc41161852c0db89))

- Pack /frame.e6 for the 7.3" panel ([#346](https://github.com/arnegiacomo/fugleramme/pull/346),
  [`82b91c5`](https://github.com/arnegiacomo/fugleramme/commit/82b91c501b8557681c2ca336828f02b8454c6982))

- Serve the frame under a base path ([#403](https://github.com/arnegiacomo/fugleramme/pull/403),
  [`f0bc396`](https://github.com/arnegiacomo/fugleramme/commit/f0bc396a4e39f805bde7ff16f5d270fa1b311bd2))

- **web**: Add a script-free /plain page for old browsers
  ([#390](https://github.com/arnegiacomo/fugleramme/pull/390),
  [`233c9fc`](https://github.com/arnegiacomo/fugleramme/commit/233c9fc7bb71f981910a5a742f75e4f62b4192d1))

### Performance Improvements

- #396 lower the memory a render needs
  ([`56682d4`](https://github.com/arnegiacomo/fugleramme/commit/56682d4e7db73f0cd925f57905189d543d17e2b2))

- Render a page about four times faster
  ([`1025bb4`](https://github.com/arnegiacomo/fugleramme/commit/1025bb40b09d9172460ed5381f696b1a3c6dd181))

### Testing

- #396 add regression tests for the memory and speed work
  ([`e4e32fe`](https://github.com/arnegiacomo/fugleramme/commit/e4e32fec75481b926fab916e344a20a6250331f7))


## v0.32.0 (2026-11-11)

### Chores

- Add HN badge to README ([#374](https://github.com/arnegiacomo/fugleramme/pull/374),
  [`40f31ea`](https://github.com/arnegiacomo/fugleramme/commit/40f31ea463c1fefdddf1e3c3677463fa8c2074ab))

- Rebox motacilla-cinerea
  ([`edcc9a5`](https://github.com/arnegiacomo/fugleramme/commit/edcc9a578fdc25f6a35d072291947f4f3079d81e))

- **assets**: #198 add Horornis diphone ([#377](https://github.com/arnegiacomo/fugleramme/pull/377),
  [`9a54d3b`](https://github.com/arnegiacomo/fugleramme/commit/9a54d3b9ad102fdab3444d8bff9b4ab78c90cea8))

- **assets**: #33 add 10 North American birds
  ([`d748aa6`](https://github.com/arnegiacomo/fugleramme/commit/d748aa635b0fbcb8ed6aceaac71d28947189c197))

- **assets**: #33 add 10 North American birds
  ([`2208cb3`](https://github.com/arnegiacomo/fugleramme/commit/2208cb3252d3ebf580829b8c72e820d8c17c6d36))

- **assets**: #33 add 2 DeKay birds, recut Buteo lineatus and drop a Setophaga coronata variant
  ([`321b12c`](https://github.com/arnegiacomo/fugleramme/commit/321b12cc87319f2adf58e8921f32438a508ca685))

- **assets**: #33 add 4 new North American birds and 2 variants
  ([#385](https://github.com/arnegiacomo/fugleramme/pull/385),
  [`a767551`](https://github.com/arnegiacomo/fugleramme/commit/a7675512a6bb90bddf6836200e9c29406a5c3823))

- **assets**: #33 add 4 North American birds
  ([#367](https://github.com/arnegiacomo/fugleramme/pull/367),
  [`6c2a751`](https://github.com/arnegiacomo/fugleramme/commit/6c2a751c1467a1c83a1fe8ed69a7fe5e3f8429e4))

- **assets**: #33 add 5 North American birds
  ([`59b26c8`](https://github.com/arnegiacomo/fugleramme/commit/59b26c8325e03020a913ce33e8f823ebc657fefc))

- **assets**: #33 add 5 North American birds
  ([#363](https://github.com/arnegiacomo/fugleramme/pull/363),
  [`4c9935b`](https://github.com/arnegiacomo/fugleramme/commit/4c9935b8d125c50c4fd444ffa94e648f7a2cbffa))

- **assets**: #33 add 6 North American birds
  ([`f4cc264`](https://github.com/arnegiacomo/fugleramme/commit/f4cc264b380f4b5db07efe5f2ac527f5bd75c81a))

- **assets**: #33 add 6 North American birds and 4 variants
  ([`c450235`](https://github.com/arnegiacomo/fugleramme/commit/c450235c567614b5c728df42cbe01d18da8e3460))

- **assets**: #33 add Campylorhynchus brunneicapillus
  ([#381](https://github.com/arnegiacomo/fugleramme/pull/381),
  [`6e8e559`](https://github.com/arnegiacomo/fugleramme/commit/6e8e559fa64d51b67cc052c2d48b8ca534a2c1ff))

- **assets**: #33 add Leucophaeus atricilla
  ([#335](https://github.com/arnegiacomo/fugleramme/pull/335),
  [`e6c1859`](https://github.com/arnegiacomo/fugleramme/commit/e6c18592994f1672498bfd8f1b80999daf766939))

- **assets**: #33 add Quiscalus major ([#331](https://github.com/arnegiacomo/fugleramme/pull/331),
  [`f622833`](https://github.com/arnegiacomo/fugleramme/commit/f622833dee5e2ec760a358920bcea76494263208))

- **assets**: #33 link the octavo cormorant plates
  ([`6b82162`](https://github.com/arnegiacomo/fugleramme/commit/6b82162af6752a45d0e5c892191d9fd6d3061291))

- **assets**: Add 4 southern African birds
  ([#366](https://github.com/arnegiacomo/fugleramme/pull/366),
  [`af01fc7`](https://github.com/arnegiacomo/fugleramme/commit/af01fc7bcc3657d95c85f6e5c85e550c004e065d))

- **assets**: Add add'l art for Icterus galbula
  ([#378](https://github.com/arnegiacomo/fugleramme/pull/378),
  [`c71f648`](https://github.com/arnegiacomo/fugleramme/commit/c71f648c018c9b463933b704eb0247043d0560e0))

- **assets**: Recut the Blue Jay from the whole Havell plate and add a Vieillot variant
  ([`2d4943f`](https://github.com/arnegiacomo/fugleramme/commit/2d4943f100519c26ac1f8859a6c23e6bbb724687))

- **assets**: Recut the Gould Phalacrocorax carbo plate
  ([`7037547`](https://github.com/arnegiacomo/fugleramme/commit/7037547efc813b53cf1b3782399997144f0bef60))

- **ci**: Print a hung test's stack and time out the pytest step
  ([#373](https://github.com/arnegiacomo/fugleramme/pull/373),
  [`09b908a`](https://github.com/arnegiacomo/fugleramme/commit/09b908a45dba3cdff76fe3d88fe5014d543e2e5f))

- **deps**: Bump the actions group with 9 updates
  ([#380](https://github.com/arnegiacomo/fugleramme/pull/380),
  [`e9670ca`](https://github.com/arnegiacomo/fugleramme/commit/e9670ca8c3099a0c24190e665ddc655a767e42f2))

- **docs**: Update HN badge ([#382](https://github.com/arnegiacomo/fugleramme/pull/382),
  [`00b443d`](https://github.com/arnegiacomo/fugleramme/commit/00b443df4e716dd24465628cc799e1788b153f6c))

### Documentation

- #368 point docs at fugleramme/clients and remove examples/ee02
  ([`ca0b6a1`](https://github.com/arnegiacomo/fugleramme/commit/ca0b6a14bb0414fe17ad501cab3befffed0511b5))

- #375 document /press for external panels
  ([`6347348`](https://github.com/arnegiacomo/fugleramme/commit/63473485eb3c207b92e2cabf9dd33eb2f2c0b78f))

- Add code of conduct and security policy
  ([`78c2b9c`](https://github.com/arnegiacomo/fugleramme/commit/78c2b9ced90396cb5124dad3f8ad49064fb7a87d))

- Run on Proxmox ([#370](https://github.com/arnegiacomo/fugleramme/pull/370),
  [`8a80d51`](https://github.com/arnegiacomo/fugleramme/commit/8a80d5152c35b993a24b7a0f2d950b1000cbbc34))

- Update similar and built-on projects
  ([`2017ba1`](https://github.com/arnegiacomo/fugleramme/commit/2017ba1b456049b3891210d1e6842e887301dd75))

### Features

- #359 rework the admin
  ([`85d544e`](https://github.com/arnegiacomo/fugleramme/commit/85d544eefc7da0697fa2e0490bf843e5bf55582e))

- An install's own update command in FUGLERAMME_UPDATE_COMMAND
  ([#371](https://github.com/arnegiacomo/fugleramme/pull/371),
  [`0c783aa`](https://github.com/arnegiacomo/fugleramme/commit/0c783aa5ea78b1075df9ffe23751cb4649730f5c))

- **admin**: Add 'since midnight' option to lookback window
  ([#376](https://github.com/arnegiacomo/fugleramme/pull/376),
  [`e757a18`](https://github.com/arnegiacomo/fugleramme/commit/e757a1841b5761d25f5d940260db4d1134823105))

### Testing

- Stub the Wi-Fi thread in the service tests
  ([`ad00eef`](https://github.com/arnegiacomo/fugleramme/commit/ad00eefec7508e01b515396ed161003823acddb2))


## v0.31.1 (2026-11-04)

### Bug Fixes

- Hotspot mode detection when running in k8s
  ([#365](https://github.com/arnegiacomo/fugleramme/pull/365),
  [`19bc241`](https://github.com/arnegiacomo/fugleramme/commit/19bc241bc6afebed9c18fe664005c14dd5133107))


## v0.31.0 (2026-11-03)

### Bug Fixes

- #293 fit long names on the single-bird page, found by @erendrake
  ([`4efacf4`](https://github.com/arnegiacomo/fugleramme/commit/4efacf485261aab872aec65a7f83d2f47b4c69b4))

- #31 show a settings gear on the kiosk on tap or mouse move
  ([`dddf2d2`](https://github.com/arnegiacomo/fugleramme/commit/dddf2d2e0ef10678f2704093ba973cfcdbd7fc4f))

- #352 install the python headers spidev builds against for inky
  ([#353](https://github.com/arnegiacomo/fugleramme/pull/353),
  [`5250be5`](https://github.com/arnegiacomo/fugleramme/commit/5250be53afca7988f67f51476e21f80c20a1de7f))

- Link how to update instead of the docker command on phones
  ([`a67ed3e`](https://github.com/arnegiacomo/fugleramme/commit/a67ed3e959007ff0dfa481bd7f26eeb2368a9919))

- Set the admin title in the portal's title face
  ([`3cc8cb6`](https://github.com/arnegiacomo/fugleramme/commit/3cc8cb6c57390887e4b2d565083bf9f0520cedd6))

- Turn on USB gadget mode when the image already ships the package
  ([`c3759d0`](https://github.com/arnegiacomo/fugleramme/commit/c3759d00e90696172fd25e1063cfdef06600504e))

### Chores

- Add dependabot for actions and uv
  ([`223889c`](https://github.com/arnegiacomo/fugleramme/commit/223889c40d6c35b352fcc4792aa6d2ca46ba7b82))

- Describe the container image on GHCR
  ([`3e26c1d`](https://github.com/arnegiacomo/fugleramme/commit/3e26c1de73dc97bd63a57058585803b408af31d5))

- Lead the release notes with new and fixed
  ([`263df59`](https://github.com/arnegiacomo/fugleramme/commit/263df5914b19e3b23029f9c97b1676136a62933d))

- **assets**: #33 add Icterus galbula, Tachycineta bicolor, Vireo gilvus and Vireo olivaceus
  ([#286](https://github.com/arnegiacomo/fugleramme/pull/286),
  [`f7863f5`](https://github.com/arnegiacomo/fugleramme/commit/f7863f56bcc761d936d6474dde39c4c22abcdfa8))

- **assets**: #344 add Pachycephala pectoralis, Pachycephala rufiventris and Colluricincla harmonica
  ([#348](https://github.com/arnegiacomo/fugleramme/pull/348),
  [`4e4f4b4`](https://github.com/arnegiacomo/fugleramme/commit/4e4f4b48e4430916803515c6d91e1391523287ff))

- **assets**: #356 add 10 Michigan birds and 4 variants
  ([`971bb69`](https://github.com/arnegiacomo/fugleramme/commit/971bb6901d3dc51713b5048ecf39b2f78d8f17b5))

- **assets**: #357 add Porzana carolina, Rallus limicola and Phoenicopterus ruber
  ([`8ff7c54`](https://github.com/arnegiacomo/fugleramme/commit/8ff7c54401307b015e1c64ce9c38d624f0a12ae1))

- **assets**: Add Diopsittaca nobilis ([#280](https://github.com/arnegiacomo/fugleramme/pull/280),
  [`14ac612`](https://github.com/arnegiacomo/fugleramme/commit/14ac6122ecaadad9faa99e43a4f438de31d053e8))

- **assets**: Rebox troglodytes-troglodytes-2 so the wren draws smaller
  ([`f46e263`](https://github.com/arnegiacomo/fugleramme/commit/f46e26363d08f65906cd1cead1d9c4510a5ba556))

- **ci**: Fetch release history without blobs
  ([`b1f9a17`](https://github.com/arnegiacomo/fugleramme/commit/b1f9a17fdf4f05f90e7cfe52c8e853d0e7e0b4bf))

- **deps**: Update the lock
  ([`1929b1e`](https://github.com/arnegiacomo/fugleramme/commit/1929b1ef607f1311919164597449d38c8642a2d6))

- **platereview**: Hide passed plates and serve the review uncached
  ([`a9991d3`](https://github.com/arnegiacomo/fugleramme/commit/a9991d3e3097aea95b933cfdb6ef3653f7c3a278))

### Documentation

- #31 point to the kiosk's settings gear in the FAQ
  ([`f26ebf5`](https://github.com/arnegiacomo/fugleramme/commit/f26ebf50547404bb9fcf3641861ae7a03b716a08))

- Drop the wrong XDG_RUNTIME_DIR from the HDMI kiosk unit
  ([`2ecb543`](https://github.com/arnegiacomo/fugleramme/commit/2ecb543207b6ee14b4a860c63866c72d0f344346))

- Hide the mouse pointer on the HDMI kiosk
  ([`d1a01bb`](https://github.com/arnegiacomo/fugleramme/commit/d1a01bbbd619055f05f0e91e94d5d244492c7022))

- Link fugleramme-artkit from Adding artwork
  ([#354](https://github.com/arnegiacomo/fugleramme/pull/354),
  [`13bfc27`](https://github.com/arnegiacomo/fugleramme/commit/13bfc276cbd15d9eecaad0b1b17a582dca61d3d6))

- Note the slow collage packing on a Pi Zero 2 W
  ([`61a1086`](https://github.com/arnegiacomo/fugleramme/commit/61a1086c02c5529bb3a27839be22b6e63c7e5e19))

### Features

- #308 set up Wi-Fi through hotspot on frames without an Inky
  ([`d1c5800`](https://github.com/arnegiacomo/fugleramme/commit/d1c5800df0b10b7b436b4b4e5ca23dd3711e1b85))

- #308 set up Wi-Fi through hotspot on the Inky frame
  ([`2e1cdb6`](https://github.com/arnegiacomo/fugleramme/commit/2e1cdb6a9a9942c27d38301bbbc5112383f26fe3))

- Show the margins in black on the panel and web view while they change
  ([`09f0436`](https://github.com/arnegiacomo/fugleramme/commit/09f04369e5d3a05d007808585bbceb095ffb240f))


## v0.30.0 (2026-10-29)

### Bug Fixes

- Add a public address for the BirdNET-Go links
  ([#317](https://github.com/arnegiacomo/fugleramme/pull/317),
  [`d3611d4`](https://github.com/arnegiacomo/fugleramme/commit/d3611d4c72d76ed84595b9b2a5715b3b2b28ae4e))

### Chores

- (ee02) improve refresh reliability ([#325](https://github.com/arnegiacomo/fugleramme/pull/325),
  [`f032654`](https://github.com/arnegiacomo/fugleramme/commit/f032654f68291f577067a596769e573d261e55ae))

- Move config variables for ee02 display out of main.py
  ([#315](https://github.com/arnegiacomo/fugleramme/pull/315),
  [`44a7d11`](https://github.com/arnegiacomo/fugleramme/commit/44a7d114c05248f740e3f10178d4d4e7f06cb9ee))

- Sort ee02 imports
  ([`d6c790f`](https://github.com/arnegiacomo/fugleramme/commit/d6c790fa90381d70858dd95f9613f898c46c9093))

- Use a neutral example address in the public address tests
  ([#318](https://github.com/arnegiacomo/fugleramme/pull/318),
  [`1bd4126`](https://github.com/arnegiacomo/fugleramme/commit/1bd4126091ca488f40c29e2ee236aaaa4ffd2cfe))

- **assets**: #236 add 3 south-east Queensland birds
  ([`4444f93`](https://github.com/arnegiacomo/fugleramme/commit/4444f933d62a49b42b8f7ab10e2903f0ffc2e37b))

- **assets**: #33 add 6 North American birds
  ([#273](https://github.com/arnegiacomo/fugleramme/pull/273),
  [`75c851a`](https://github.com/arnegiacomo/fugleramme/commit/75c851a17cb2156f67760e1f8ca07b0ae27b8c90))

- **assets**: #33 add 9 North American birds
  ([`1d46afa`](https://github.com/arnegiacomo/fugleramme/commit/1d46afab80041fff1b77ca3b35ee0f8fb616f957))

- **assets**: #33 add Ammodramus savannarum
  ([#340](https://github.com/arnegiacomo/fugleramme/pull/340),
  [`f9a557a`](https://github.com/arnegiacomo/fugleramme/commit/f9a557aaeea7a5aab109a52c01856ede672710c5))

- **assets**: #33 add Catharus guttatus ([#322](https://github.com/arnegiacomo/fugleramme/pull/322),
  [`4f85966`](https://github.com/arnegiacomo/fugleramme/commit/4f85966714443234baa6bc6c47ad1291c8bb7c93))

- **assets**: #33 add Chaetura pelagica ([#320](https://github.com/arnegiacomo/fugleramme/pull/320),
  [`1bb2f27`](https://github.com/arnegiacomo/fugleramme/commit/1bb2f278dd3e7a0859449f9867bbfccc9336ec2c))

- **assets**: #33 add Corvus ossifragus ([#312](https://github.com/arnegiacomo/fugleramme/pull/312),
  [`f664846`](https://github.com/arnegiacomo/fugleramme/commit/f664846dcb2bc742d06575e83176d742c7314e63))

- **assets**: #33 add Corvus ossifragus variant
  ([#319](https://github.com/arnegiacomo/fugleramme/pull/319),
  [`632c9b2`](https://github.com/arnegiacomo/fugleramme/commit/632c9b27c4e02c5c69a1e2342385d16e75870290))

- **assets**: #33 add Dendrocygna autumnalis
  ([#321](https://github.com/arnegiacomo/fugleramme/pull/321),
  [`1a015dd`](https://github.com/arnegiacomo/fugleramme/commit/1a015dddc5c34a550101870764f7de0d103cf0c2))

- **assets**: #33 add Gallinago delicata
  ([#341](https://github.com/arnegiacomo/fugleramme/pull/341),
  [`cecfe92`](https://github.com/arnegiacomo/fugleramme/commit/cecfe927a003e6d978b2ef62b4ed8621117a6522))

- **assets**: #33 add Hylocichla mustelina, Vireo flavifrons and Empidonax virescens
  ([#272](https://github.com/arnegiacomo/fugleramme/pull/272),
  [`0d0f42f`](https://github.com/arnegiacomo/fugleramme/commit/0d0f42f14681c271643a4d4fdf574d29d2e03629))

- **assets**: #33 add Passerculus sandwichensis
  ([#311](https://github.com/arnegiacomo/fugleramme/pull/311),
  [`63738b7`](https://github.com/arnegiacomo/fugleramme/commit/63738b7e2882b1238f366c026aa60ebc51f39b33))

- **assets**: #33 add Polioptila caerulea
  ([#266](https://github.com/arnegiacomo/fugleramme/pull/266),
  [`dfb9587`](https://github.com/arnegiacomo/fugleramme/commit/dfb9587897a46f85d9da00c38adf5f9c1a21eeec))

- **assets**: #33 add Progne subis ([#339](https://github.com/arnegiacomo/fugleramme/pull/339),
  [`b7fec6f`](https://github.com/arnegiacomo/fugleramme/commit/b7fec6f77311622e0f5fbfcf1853d01ca820ac1e))

- **assets**: #33 add Setophaga americana
  ([#324](https://github.com/arnegiacomo/fugleramme/pull/324),
  [`06986e5`](https://github.com/arnegiacomo/fugleramme/commit/06986e5944c11922c0ef6efbfb9a1279c4230467))

- **assets**: #33 add Sturnella magna ([#323](https://github.com/arnegiacomo/fugleramme/pull/323),
  [`3e3afdf`](https://github.com/arnegiacomo/fugleramme/commit/3e3afdf13bfb3d5bb6b512e029006eb75746fd6c))

- **assets**: #33 add winter wren ([#338](https://github.com/arnegiacomo/fugleramme/pull/338),
  [`4b0caf0`](https://github.com/arnegiacomo/fugleramme/commit/4b0caf0a31e512ff0aaff8d9c29654c7af965437))

- **assets**: Add Australian brushturkey
  ([#252](https://github.com/arnegiacomo/fugleramme/pull/252),
  [`febc36f`](https://github.com/arnegiacomo/fugleramme/commit/febc36f36ce9be9569b4deb8e975d15c1fac3c09))

- **assets**: Box long bills, tails, legs and wings short of their tips
  ([`2cf70e5`](https://github.com/arnegiacomo/fugleramme/commit/2cf70e50bd3758537c26c3ad7adb7d6da0bf6b76))

- **docs**: Add a frame from France in showase
  ([#329](https://github.com/arnegiacomo/fugleramme/pull/329),
  [`e93bd55`](https://github.com/arnegiacomo/fugleramme/commit/e93bd554826863ec6e83138463992d3f8521b0f8))

- **docs**: External EE02 panel self-update(#326)
  ([`0ba5d83`](https://github.com/arnegiacomo/fugleramme/commit/0ba5d8322744904d88928cddab7c4fc66c7b00fb))

- **ee02**: Buttons force a redraw or an update check, LED reports the wake
  ([#327](https://github.com/arnegiacomo/fugleramme/pull/327),
  [`bc3e290`](https://github.com/arnegiacomo/fugleramme/commit/bc3e290dc13c33e48eb66be2871d6d81a9cc21ab))

### Documentation

- Link the Tesserae widget
  ([`a8a96fd`](https://github.com/arnegiacomo/fugleramme/commit/a8a96fd7f79d61e314d15c5a73d406505b1ad333))

- Reword Tesserae to fit one line
  ([`e0df4b9`](https://github.com/arnegiacomo/fugleramme/commit/e0df4b9dc790c6483fabd890987901a70eeae40b))

- Update ee02 documentation for config.py
  ([#316](https://github.com/arnegiacomo/fugleramme/pull/316),
  [`d3f7e5b`](https://github.com/arnegiacomo/fugleramme/commit/d3f7e5be2042ac9bf656ee2b1977a7a5918a25ea))

- **showcase**: Add a frame in Swanton, shared by @rjbenfield in #146
  ([`00667c1`](https://github.com/arnegiacomo/fugleramme/commit/00667c193b24310dc6676c29889d13ce001a3452))

- **showcase**: Add a frame reading five BirdWeather stations around Bergen
  ([`ce2b34d`](https://github.com/arnegiacomo/fugleramme/commit/ce2b34dc8f7890b6df74d3253cbd8507a2884035))

### Features

- #332 serve the panel page as a dithered image at /frame.png
  ([#334](https://github.com/arnegiacomo/fugleramme/pull/334),
  [`e43b21c`](https://github.com/arnegiacomo/fugleramme/commit/e43b21c9c59d711475b9cd88c544e10d3b43f932))

- #333 add /press API to allow external frames to "press buttons" remotely
  ([#336](https://github.com/arnegiacomo/fugleramme/pull/336),
  [`2bfa130`](https://github.com/arnegiacomo/fugleramme/commit/2bfa13069c1cd5b05fdc49761511fe8969b2ac8e))

- Add an inky-based fugleramme external client & authenticate `/press` endpoint
  ([#337](https://github.com/arnegiacomo/fugleramme/pull/337),
  [`2c8755d`](https://github.com/arnegiacomo/fugleramme/commit/2c8755d6bccf4c14f282054ee93f1a9f2a29c5f7))

- Configurable external panel size
  ([`40b24df`](https://github.com/arnegiacomo/fugleramme/commit/40b24dfe17343aa9319bffdb60de2fb51693883c))


## v0.29.0 (2026-10-22)

### Bug Fixes

- #263 offer BirdWeather in the installer
  ([`6185efe`](https://github.com/arnegiacomo/fugleramme/commit/6185efe1a5e3023b6f81ea8f4091e7eb708f01db))

- #294 read each timestamp at its own season's UTC offset
  ([#301](https://github.com/arnegiacomo/fugleramme/pull/301),
  [`6b265b5`](https://github.com/arnegiacomo/fugleramme/commit/6b265b5a74d0f5a88f37bfdf54ada6ed735378ad))

- #302 pick each bird's variant by day, so residents show their other plates
  ([#304](https://github.com/arnegiacomo/fugleramme/pull/304),
  [`09bb86d`](https://github.com/arnegiacomo/fugleramme/commit/09bb86db55af31cdffc2c561a951a27beecca8b2))

- Bump inky to 2.6.0 for the 13.3" busy wait
  ([`562f263`](https://github.com/arnegiacomo/fugleramme/commit/562f2637b0c1911d56979cbd553041501eb7587d))

- Clear a stale index.lock before the update checks out
  ([#298](https://github.com/arnegiacomo/fugleramme/pull/298),
  [`baaa998`](https://github.com/arnegiacomo/fugleramme/commit/baaa9988853ddf4f36f98b63fef7e42f48d675c8))

- Hold the page when a render fails and roll back a failed update
  ([#292](https://github.com/arnegiacomo/fugleramme/pull/292),
  [`c105646`](https://github.com/arnegiacomo/fugleramme/commit/c105646051f4526ac96d07cbc443c110c533757b))

- Read each detection at its own UTC offset
  ([#306](https://github.com/arnegiacomo/fugleramme/pull/306),
  [`3caf540`](https://github.com/arnegiacomo/fugleramme/commit/3caf540b5c22b805ee022b5403d1c40129c6169b))

- Treat an unreadable detector answer as unavailable and forget expired answers
  ([#296](https://github.com/arnegiacomo/fugleramme/pull/296),
  [`83cccb2`](https://github.com/arnegiacomo/fugleramme/commit/83cccb23abca18b4c471351ae7cd179d0a9fa74d))

- Upgrade ca-certificates when building the image
  ([`08e413f`](https://github.com/arnegiacomo/fugleramme/commit/08e413f054ce6cb5b7878af561ddb1cd6b19bdc7))

- **render**: #76 draw panel labels in mode "1" for FreeType's mono hinting
  ([#285](https://github.com/arnegiacomo/fugleramme/pull/285),
  [`44bc109`](https://github.com/arnegiacomo/fugleramme/commit/44bc1090c8eb89b2d1351589ddc17dbc68828659))

### Chores

- Add pi-test skill ([#284](https://github.com/arnegiacomo/fugleramme/pull/284),
  [`d09c0f6`](https://github.com/arnegiacomo/fugleramme/commit/d09c0f6243ef7a4b1fc1818b0d8d83328c0f7667))

- Pin BirdNET-Go 20261014
  ([`dd18b99`](https://github.com/arnegiacomo/fugleramme/commit/dd18b99f083fb0b13d9c3a37ae0b1e75f927f77f))

- **assets**: #268 add Spizelloides arborea, found by @blazedsonic
  ([`0624603`](https://github.com/arnegiacomo/fugleramme/commit/06246034be40b629ecc9a906157e95ebfe7d0125))

- **assets**: #33 add four Haliaeetus leucocephalus
  ([#300](https://github.com/arnegiacomo/fugleramme/pull/300),
  [`cde521a`](https://github.com/arnegiacomo/fugleramme/commit/cde521a8d0f95e5e08deec9938e19c8fedfe35eb))

- **assets**: #33 add Geothlypis formosa, Vireo griseus and Contopus virens
  ([#270](https://github.com/arnegiacomo/fugleramme/pull/270),
  [`6a9478f`](https://github.com/arnegiacomo/fugleramme/commit/6a9478f370e767b46b0b16fbc2885b70e0ea47a9))

- **assets**: #33 add Sayornis nigricans
  ([#282](https://github.com/arnegiacomo/fugleramme/pull/282),
  [`6202169`](https://github.com/arnegiacomo/fugleramme/commit/6202169be40529dcd388389bf5beb44c2a42e9ad))

- **assets**: #33 add Setophaga palmarum
  ([#303](https://github.com/arnegiacomo/fugleramme/pull/303),
  [`910bc18`](https://github.com/arnegiacomo/fugleramme/commit/910bc18b9f7abbc7892812e632cbe5d01b2e46e7))

- **assets**: Resize sialia-sialis-2 ([#295](https://github.com/arnegiacomo/fugleramme/pull/295),
  [`1a73c1c`](https://github.com/arnegiacomo/fugleramme/commit/1a73c1c404c53f2c3877705af1b42660dab95040))

- **tools**: Add zoom and pan to the plate review
  ([`4090a47`](https://github.com/arnegiacomo/fugleramme/commit/4090a47e06e53256ea0b068aaefa6eb6894f3cfa))

### Documentation

- Ask artwork contributors for one PR at a time
  ([`fda1d3a`](https://github.com/arnegiacomo/fugleramme/commit/fda1d3a1956112a5e115b735290b2f2f303401b0))

- Mark the GOSIM Spotlight as past
  ([`4c41f77`](https://github.com/arnegiacomo/fugleramme/commit/4c41f772a0574e4348f6ff722b1acf97d536fc8b))

- Show GOSIM and Trendshift badges in the readme
  ([`0054484`](https://github.com/arnegiacomo/fugleramme/commit/0054484c75128892684cf00b723145b1a9ff566a))

### Features

- #262 find BirdWeather stations near a place
  ([`5f92c3c`](https://github.com/arnegiacomo/fugleramme/commit/5f92c3c9f3cdb6405e8efe5ceaa857269c7cebe5))

- #262 read birds from BirdWeather stations
  ([`8dd47fb`](https://github.com/arnegiacomo/fugleramme/commit/8dd47fb201d51382c694c04fc4c106045317d3ec))

- Add a home-screen icon and favicon ([#283](https://github.com/arnegiacomo/fugleramme/pull/283),
  [`4f379ad`](https://github.com/arnegiacomo/fugleramme/commit/4f379adea683ce2f46292a735310d4af9dfc7318))

- Keep the latest heard species under a limit
  ([`3a7000c`](https://github.com/arnegiacomo/fugleramme/commit/3a7000c872d79d074521d228f51d8789120ddec7))

### Testing

- Keep the service tests off a real panel
  ([`5e00d9b`](https://github.com/arnegiacomo/fugleramme/commit/5e00d9b00309ef7df2326969d4f456e899ea8b7b))


## v0.28.1 (2026-10-15)

### Bug Fixes

- #258 clarify fugleramme-check examples
  ([`ac5e51b`](https://github.com/arnegiacomo/fugleramme/commit/ac5e51b11010669262a355087125640ad4d931ba))

- #258 tidy cli help
  ([`c109e87`](https://github.com/arnegiacomo/fugleramme/commit/c109e871d91cf8d7a2f70f22f8d39e16f12c0bda))

- #258 tolerate slow detectors
  ([`692f699`](https://github.com/arnegiacomo/fugleramme/commit/692f6999189a46d735ca316bf890756a6276604f))

- Ship geometry.json in the image so bird boxes size the collage
  ([#274](https://github.com/arnegiacomo/fugleramme/pull/274),
  [`33b943b`](https://github.com/arnegiacomo/fugleramme/commit/33b943b41222b980f7bde913f3453028ea401fe7))

- Stop a new bird with no artwork from repainting the page
  ([`6a5c4c0`](https://github.com/arnegiacomo/fugleramme/commit/6a5c4c0275cbf35cf77a269e73920aaf3a571d1e))

### Chores

- #258 fix flaky cache tests
  ([`28752f8`](https://github.com/arnegiacomo/fugleramme/commit/28752f81ae9be8138cedef6012c8bd5e723d32ef))

- Support https from XIAO EE02 ([#259](https://github.com/arnegiacomo/fugleramme/pull/259),
  [`e928bba`](https://github.com/arnegiacomo/fugleramme/commit/e928bba6c005161a7f2f561dcd910671285761d7))

- **assets**: #226 replace the generative perches with nine new cuts
  ([`a5e4708`](https://github.com/arnegiacomo/fugleramme/commit/a5e4708bc396235088a60cd2f34481deae69c45c))

- **assets**: #236 add 3 south-east Queensland birds
  ([`973b8b2`](https://github.com/arnegiacomo/fugleramme/commit/973b8b2b26f6a2e3a30f59ba79af8e1b17e858ca))

- **assets**: #236 recut the currawong's tail and the cockatoo's raised tail
  ([`93593ac`](https://github.com/arnegiacomo/fugleramme/commit/93593acfad325238935ea052f7bbfcddf7462fa3))

- **assets**: #33 add 4 western North American birds
  ([#265](https://github.com/arnegiacomo/fugleramme/pull/265),
  [`f2347f5`](https://github.com/arnegiacomo/fugleramme/commit/f2347f56b5fb02c9e8ca770b9bbf5e4224164e8e))

- **assets**: #33 add 5 south-eastern North American birds
  ([#271](https://github.com/arnegiacomo/fugleramme/pull/271),
  [`551bbad`](https://github.com/arnegiacomo/fugleramme/commit/551bbad048e8b644a733db120f0f9c6578da50ba))

- **assets**: #33 add an Audubon yellow-bellied sapsucker
  ([#275](https://github.com/arnegiacomo/fugleramme/pull/275),
  [`220610f`](https://github.com/arnegiacomo/fugleramme/commit/220610fa6ceb174fd431a792f8b01a6a03f5b233))

- **assets**: #33 add Baeolophus bicolor variant
  ([#212](https://github.com/arnegiacomo/fugleramme/pull/212),
  [`e8a2cc6`](https://github.com/arnegiacomo/fugleramme/commit/e8a2cc683db8e8b4c4bf6acd8048da36771b0cab))

- **assets**: #33 add Catharus ustulatus
  ([#260](https://github.com/arnegiacomo/fugleramme/pull/260),
  [`3190f35`](https://github.com/arnegiacomo/fugleramme/commit/3190f35d10a3b2b41030e011847b5ad7ae573a89))

- **assets**: #33 add Geothlypis trichas
  ([#264](https://github.com/arnegiacomo/fugleramme/pull/264),
  [`e13acdc`](https://github.com/arnegiacomo/fugleramme/commit/e13acdcd9d49de51e197190e3ea57f16a056c609))

- **assets**: #33 add Haemorhous purpureus
  ([#269](https://github.com/arnegiacomo/fugleramme/pull/269),
  [`ca967a0`](https://github.com/arnegiacomo/fugleramme/commit/ca967a0f6d064e2fa489de5d212a8676329c7c66))

- **assets**: #33 add sayornis-phoebe ([#256](https://github.com/arnegiacomo/fugleramme/pull/256),
  [`83a7f36`](https://github.com/arnegiacomo/fugleramme/commit/83a7f363ce47b4b69b9df763c414df70b0ad5959))

- **assets**: #33 add Troglodytes pacificus and Passerella iliaca
  ([#257](https://github.com/arnegiacomo/fugleramme/pull/257),
  [`53a45ef`](https://github.com/arnegiacomo/fugleramme/commit/53a45ef3d6abe696604caef918223dfff6030e12))

- **assets**: #33 add yellow-bellied sapsucker and scarlet tanager
  ([#255](https://github.com/arnegiacomo/fugleramme/pull/255),
  [`e6a51e5`](https://github.com/arnegiacomo/fugleramme/commit/e6a51e5f2be21029a1ba2e84a8fac058b7021b59))

- **assets**: #33 add Zonotrichia albicollis
  ([#267](https://github.com/arnegiacomo/fugleramme/pull/267),
  [`0694c9f`](https://github.com/arnegiacomo/fugleramme/commit/0694c9fd9fc4b9be0cd824f0a3467f01c5d6815d))

- **assets**: Add 4 China birds
  ([`3ba31b1`](https://github.com/arnegiacomo/fugleramme/commit/3ba31b1a0fac40b1fc2a812965cd44e20dcdb91a))

- **assets**: Add five Australian birds ([#261](https://github.com/arnegiacomo/fugleramme/pull/261),
  [`633de51`](https://github.com/arnegiacomo/fugleramme/commit/633de51e0089467f0f7b5606a5e58224520c70c0))

- **assets**: Add south African birds ([#254](https://github.com/arnegiacomo/fugleramme/pull/254),
  [`6fa0b7b`](https://github.com/arnegiacomo/fugleramme/commit/6fa0b7bf60106cef5b927ea3d54e34dec50280b7))

- **assets**: Recut 6 classic plates with even halos
  ([`0ddc995`](https://github.com/arnegiacomo/fugleramme/commit/0ddc995d03e39030145284809812af9efa216143))

- **assets**: Recut 8 classic plates from better scans
  ([`6887775`](https://github.com/arnegiacomo/fugleramme/commit/6887775fd0c7d5fcdf748b2966992df3ce6ce183))

### Documentation

- #226 allow generative image models only for small masked repairs
  ([`1be63e5`](https://github.com/arnegiacomo/fugleramme/commit/1be63e51532529ea1c72e30a7441ca5ae62711d3))

- Add a languages page
  ([`43fbf20`](https://github.com/arnegiacomo/fugleramme/commit/43fbf207cb7e45c9d0db9a5338397c5ee4f70631))

- Add a mounting page with the 7.3" frame and printed parts
  ([`463de41`](https://github.com/arnegiacomo/fugleramme/commit/463de414428ed983fcbff12dd6947d64819f66aa))

- Link to 'Backyard Birds'
  ([`6ede4a5`](https://github.com/arnegiacomo/fugleramme/commit/6ede4a5b6c4130d33b91f9b2ee4b53232133daf3))

- Point the readme showcase link at the docs site
  ([`725319a`](https://github.com/arnegiacomo/fugleramme/commit/725319a52294c6aefac4c7b9c85429972bac08f0))

- Point the watchtower link at the maintained fork
  ([`f81e7ae`](https://github.com/arnegiacomo/fugleramme/commit/f81e7ae6b0be8225567c45af1594fe54ec4a3638))

- Refresh the readme with new photos and a redraw gif
  ([`558f1b1`](https://github.com/arnegiacomo/fugleramme/commit/558f1b16a96535c63449d5541373866937efe5fb))

- Tidy the docs home page and fix stale bits
  ([`73f0324`](https://github.com/arnegiacomo/fugleramme/commit/73f032432a954dbaeeca6596ff93bd04e4f7bc21))


## v0.28.0 (2026-10-08)

### Bug Fixes

- **render**: Boost contrast on the panel, leaving paper and halos
  ([`af06c97`](https://github.com/arnegiacomo/fugleramme/commit/af06c97806b73efb1d6d66c37c28d1b1a42fb7ba))

### Chores

- **assets**: #192 add three Pitangus sulphuratus
  ([#220](https://github.com/arnegiacomo/fugleramme/pull/220),
  [`3d3a467`](https://github.com/arnegiacomo/fugleramme/commit/3d3a46727d255131ead35eaa034a756da04b93b0))

- **assets**: #197 add spodiopsar-cineraceus
  ([#242](https://github.com/arnegiacomo/fugleramme/pull/242),
  [`c32b034`](https://github.com/arnegiacomo/fugleramme/commit/c32b034de307cc33f48a25f906e1f7e1295ea249))

- **assets**: #230 #33 add thryomanes-bewickii
  ([#231](https://github.com/arnegiacomo/fugleramme/pull/231),
  [`38a40da`](https://github.com/arnegiacomo/fugleramme/commit/38a40da20b1f00b1b3d105221f8b1e8e03e09091))

- **assets**: #33 #226 add sitta-pygmaea-2 from Audubon plate 415
  ([`a1a4c94`](https://github.com/arnegiacomo/fugleramme/commit/a1a4c944213124f46c56e25b83fa65c8761ea618))

- **assets**: #33 add artwork for Passerina ciris
  ([#233](https://github.com/arnegiacomo/fugleramme/pull/233),
  [`d3b3a20`](https://github.com/arnegiacomo/fugleramme/commit/d3b3a20df3903b376fd43cde3dcb00f501dba772))

- **assets**: #33 add certhia-americana ([#237](https://github.com/arnegiacomo/fugleramme/pull/237),
  [`8a710e8`](https://github.com/arnegiacomo/fugleramme/commit/8a710e8644b5b990c821ffab863963903922c081))

- **assets**: #33 add contopus cooperi, myiarchus crinitus (2) and tyrannus tyrannus
  ([#235](https://github.com/arnegiacomo/fugleramme/pull/235),
  [`4148f25`](https://github.com/arnegiacomo/fugleramme/commit/4148f25e73df5ef245546211b47371e93867e514))

- **assets**: #33 add Ixoreus naevius ([#253](https://github.com/arnegiacomo/fugleramme/pull/253),
  [`48c9571`](https://github.com/arnegiacomo/fugleramme/commit/48c9571513f668ad45121e71d06a58e694b6e00b))

- **assets**: #33 add meleagris gallopavo
  ([#239](https://github.com/arnegiacomo/fugleramme/pull/239),
  [`4051973`](https://github.com/arnegiacomo/fugleramme/commit/4051973a2a8e1470b123ea4a041e4e3d973689c6))

- **assets**: #33 add Sturnella neglecta
  ([#240](https://github.com/arnegiacomo/fugleramme/pull/240),
  [`b0decfd`](https://github.com/arnegiacomo/fugleramme/commit/b0decfd9c5801e9f8127e7d8bc76edc8fc004b97))

- **assets**: Add 3 China birds
  ([`450d85b`](https://github.com/arnegiacomo/fugleramme/commit/450d85bda4274c4cb743564b2c947a7481cab365))

- **assets**: Add 5 Guangdong birds
  ([`2858f56`](https://github.com/arnegiacomo/fugleramme/commit/2858f56449f25a0bb65dca0246bb7e2b59f372df))

- **assets**: Add Australian bar-shouldered dove
  ([#225](https://github.com/arnegiacomo/fugleramme/pull/225),
  [`c916e51`](https://github.com/arnegiacomo/fugleramme/commit/c916e51c6e0f3ddb99b8b65497212c5344a8fc97))

- **assets**: Add Australian bell miner ([#246](https://github.com/arnegiacomo/fugleramme/pull/246),
  [`cb3bfe5`](https://github.com/arnegiacomo/fugleramme/commit/cb3bfe56ac1b71ea2daf10c49aa592337ed30499))

- **assets**: Add Australian blue-faced honeyeater
  ([#243](https://github.com/arnegiacomo/fugleramme/pull/243),
  [`76ae059`](https://github.com/arnegiacomo/fugleramme/commit/76ae059a1058e06aad9706170b545589b709e596))

- **assets**: Add Australian little friarbird
  ([#245](https://github.com/arnegiacomo/fugleramme/pull/245),
  [`c898a1b`](https://github.com/arnegiacomo/fugleramme/commit/c898a1ba38d951d5c5c70cdf36ef7ad07ee703f8))

- **assets**: Add Australian masked lapwing
  ([#234](https://github.com/arnegiacomo/fugleramme/pull/234),
  [`cbedf11`](https://github.com/arnegiacomo/fugleramme/commit/cbedf11b01c04d814e9ae7922c5bc83d0f70d490))

- **assets**: Add Australian raven ([#241](https://github.com/arnegiacomo/fugleramme/pull/241),
  [`fca7daa`](https://github.com/arnegiacomo/fugleramme/commit/fca7daaa4d8c973607ecf81ccf6b73c5bd13cc07))

- **assets**: Add Australian scarlet myzomela
  ([#251](https://github.com/arnegiacomo/fugleramme/pull/251),
  [`3170a9c`](https://github.com/arnegiacomo/fugleramme/commit/3170a9c90ab326637fc7697def258ac27e42bcc1))

- **assets**: Add Australian white-breasted woodswallow
  ([#244](https://github.com/arnegiacomo/fugleramme/pull/244),
  [`60ec61a`](https://github.com/arnegiacomo/fugleramme/commit/60ec61a6e00b61bfd08234462804d7cd84ab92b6))

- **assets**: Give each attribution key one person
  ([`3d7a96c`](https://github.com/arnegiacomo/fugleramme/commit/3d7a96cfc38ee69be3af1f6ca11ecee16bb1b51b))

- **tools**: Add a crop preview page to the plate review
  ([#249](https://github.com/arnegiacomo/fugleramme/pull/249),
  [`156908b`](https://github.com/arnegiacomo/fugleramme/commit/156908bf486249b47935b28caaa09c08cb0c0a32))

### Documentation

- Add a coverage world map to the species page
  ([`6220250`](https://github.com/arnegiacomo/fugleramme/commit/62202503ddd059875367046d472d564840cd9cc6))

### Features

- #247 serve the panel page at /frame.e6 for external e-ink panels
  ([#247](https://github.com/arnegiacomo/fugleramme/pull/247),
  [`89ebaa2`](https://github.com/arnegiacomo/fugleramme/commit/89ebaa2d35d65a3b56612218a4a5306ada12f189))

- **i18n**: #238 offer BirdNET-Go's own species language
  ([`79e7ede`](https://github.com/arnegiacomo/fugleramme/commit/79e7ede98fd8abfa40f01b0bdcd665dca7486583))


## v0.27.1 (2026-10-04)

### Bug Fixes

- **admin**: Add a footer with version, source, bug report and sponsor links
  ([`5f0bb89`](https://github.com/arnegiacomo/fugleramme/commit/5f0bb89af94176a5632764e2acf1353fb2557c1f))

- **admin**: Fold the header links behind a menu button on phones
  ([`908acca`](https://github.com/arnegiacomo/fugleramme/commit/908acca2b03856d56c51eb0d44d0345d7b7e8dda))

- **admin**: Stretch the tabs to the screen width on phones
  ([`a0ecbed`](https://github.com/arnegiacomo/fugleramme/commit/a0ecbede6747c4f20d438cb48015f7594ae558df))

### Chores

- **assets**: #159 #33 add Steller's jay by Bob Hines
  ([#161](https://github.com/arnegiacomo/fugleramme/pull/161),
  [`31f5481`](https://github.com/arnegiacomo/fugleramme/commit/31f5481fb3134685fff42e57176e83fb3d41b4af))

- **assets**: #33 add branta-hutchinsii ([#229](https://github.com/arnegiacomo/fugleramme/pull/229),
  [`16f9b5e`](https://github.com/arnegiacomo/fugleramme/commit/16f9b5e6ee80950c1a470dca76eac765cfe0f0ce))

- **assets**: #33 Add Passerina cyanea ([#228](https://github.com/arnegiacomo/fugleramme/pull/228),
  [`4cf046a`](https://github.com/arnegiacomo/fugleramme/commit/4cf046ad10cfe8d9f4a76d8538a43e9f26749b7b))

- **ci**: Credit commit authors in the release notes
  ([`21ef8b0`](https://github.com/arnegiacomo/fugleramme/commit/21ef8b08e5245b230224c28b397917e28cd04146))

### Documentation

- **showcase**: Add a frame in Victoria, shared by @SeanAJ in #224
  ([`19d53b2`](https://github.com/arnegiacomo/fugleramme/commit/19d53b2a8f384eedc0eed588bef59ed578a2032a))


## v0.27.0 (2026-10-04)

### Chores

- #184 add the frame tab and a margin per edge for the panel
  ([`bf15cdc`](https://github.com/arnegiacomo/fugleramme/commit/bf15cdc90b328d28fc086805bd7161e810b649e9))

- #54 link species names in the admin to BirdNET-Go
  ([`6ea962b`](https://github.com/arnegiacomo/fugleramme/commit/6ea962bd9253e6c88f04477a494ea12f25a8bcf3))

- Skip the preview commit when the render is unchanged
  ([`7d106ab`](https://github.com/arnegiacomo/fugleramme/commit/7d106abdf02593f2cc4bfb7e9afbf8be87758f7e))

- **admin**: Add birds without art to the detector tab
  ([`d6e7194`](https://github.com/arnegiacomo/fugleramme/commit/d6e71946a34cd64bfe6b8d033f586dddd5819410))

- **admin**: Refresh the preview when new birds arrive
  ([`f0899fe`](https://github.com/arnegiacomo/fugleramme/commit/f0899feb3072b6fcd6fe21cd316081b09a83a486))

- **admin**: Rename the names block to Labels
  ([`8d3c224`](https://github.com/arnegiacomo/fugleramme/commit/8d3c224653bf3e61de5b5baffc76b5f7adaefcab))

- **assets**: #194 add two Cracticus torquatus
  ([#217](https://github.com/arnegiacomo/fugleramme/pull/217),
  [`06246d3`](https://github.com/arnegiacomo/fugleramme/commit/06246d3f9bd3bae5b2c81dc86594d29e484a64e7))

- **assets**: #33 #202 add three Psaltriparus minimus
  ([#213](https://github.com/arnegiacomo/fugleramme/pull/213),
  [`8102177`](https://github.com/arnegiacomo/fugleramme/commit/8102177033c4101612723780fcf0665990ee24b9))

- **assets**: #33 add 2 North American birds
  ([#201](https://github.com/arnegiacomo/fugleramme/pull/201),
  [`95abd76`](https://github.com/arnegiacomo/fugleramme/commit/95abd7611347b4e33ac18461a83c2f3c68bf5ab1))

- **assets**: #33 add 3 North American warblers
  ([#199](https://github.com/arnegiacomo/fugleramme/pull/199),
  [`789254e`](https://github.com/arnegiacomo/fugleramme/commit/789254eeb8a3faf5818e0903fa8dd6f1fe8e6ac2))

- **assets**: #33 add 4 North American birds
  ([#151](https://github.com/arnegiacomo/fugleramme/pull/151),
  [`cd39fe2`](https://github.com/arnegiacomo/fugleramme/commit/cd39fe288d858ae37a28aad975f1c583f74f1505))

- **assets**: #33 add a second Aphelocoma californica
  ([#207](https://github.com/arnegiacomo/fugleramme/pull/207),
  [`fd3fd8f`](https://github.com/arnegiacomo/fugleramme/commit/fd3fd8f1133af91a8d9be55c4490ea68a998669e))

- **assets**: #33 add Aphelocoma californica
  ([#204](https://github.com/arnegiacomo/fugleramme/pull/204),
  [`0bdf28a`](https://github.com/arnegiacomo/fugleramme/commit/0bdf28a88b706053cc6cf56562e94e59a19ea957))

- **assets**: #33 add Carolina wren alternative
  ([#206](https://github.com/arnegiacomo/fugleramme/pull/206),
  [`18f5fa3`](https://github.com/arnegiacomo/fugleramme/commit/18f5fa3541bb045d85a20138d6615b6b80cb8d1d))

- **assets**: #33 add Colinus virginianus
  ([#203](https://github.com/arnegiacomo/fugleramme/pull/203),
  [`8e8b003`](https://github.com/arnegiacomo/fugleramme/commit/8e8b0034f069b4d3b021bc7195482c1fe7caf880))

- **assets**: #33 add Cyanocitta stelleri by Swainson
  ([#215](https://github.com/arnegiacomo/fugleramme/pull/215),
  [`c1888cf`](https://github.com/arnegiacomo/fugleramme/commit/c1888cf0b90a95d9a1608925eaa8808e8eb4c365))

- **assets**: #33 add Poecile carolinensis
  ([#205](https://github.com/arnegiacomo/fugleramme/pull/205),
  [`bca2908`](https://github.com/arnegiacomo/fugleramme/commit/bca2908bcbce5eb75fddc5e5f758ec254ec643d1))

- **assets**: #33 add Regulus Satrapa ([#187](https://github.com/arnegiacomo/fugleramme/pull/187),
  [`5662a84`](https://github.com/arnegiacomo/fugleramme/commit/5662a84de84876c60cc1677bf48c4f8ef6674ab2))

- **assets**: #33 add Selasphorus rufus ([#209](https://github.com/arnegiacomo/fugleramme/pull/209),
  [`ccc42c6`](https://github.com/arnegiacomo/fugleramme/commit/ccc42c669d0662d77c5d433108b2c9e43b0ffb58))

- **assets**: #33 add three western North American birds
  ([#219](https://github.com/arnegiacomo/fugleramme/pull/219),
  [`f4f6bf0`](https://github.com/arnegiacomo/fugleramme/commit/f4f6bf0badcb9448770d64c898e0cadc17cf933c))

- **assets**: #33 add two Spizella passerina variants
  ([#210](https://github.com/arnegiacomo/fugleramme/pull/210),
  [`8ca0cb4`](https://github.com/arnegiacomo/fugleramme/commit/8ca0cb4636d325ad6c59b40c62ebd4ea7d28c2b5))

- **assets**: #44 add 12 birds, building on @Mechazawa's #133
  ([`93b1276`](https://github.com/arnegiacomo/fugleramme/commit/93b127641bfbd80827f63dfe80d14e4bee676c37))

- **assets**: #44 add 6 birds
  ([`8887e04`](https://github.com/arnegiacomo/fugleramme/commit/8887e04680f733e3f5147eed214b0fea5b36c5d4))

- **assets**: #44 add 7 birds, building on @Mechazawa's #133
  ([`f64860c`](https://github.com/arnegiacomo/fugleramme/commit/f64860c24600e4d9cf3e22a38e19324d60e21acd))

- **assets**: Add 5 southern African species
  ([#186](https://github.com/arnegiacomo/fugleramme/pull/186),
  [`949f10e`](https://github.com/arnegiacomo/fugleramme/commit/949f10efefc44766e54da718c8cebb21f3217e85))

- **assets**: Add 6 Shenzhen birds
  ([`7ae292c`](https://github.com/arnegiacomo/fugleramme/commit/7ae292c731e8779169b717c7e73ac96a195786a7))

- **assets**: Add artwork for Molothrus ater
  ([#211](https://github.com/arnegiacomo/fugleramme/pull/211),
  [`4c73205`](https://github.com/arnegiacomo/fugleramme/commit/4c73205dc82f4bc58288d675437015aa7e1c3a52))

- **assets**: Add Australian black-faced cuckooshrike
  ([#179](https://github.com/arnegiacomo/fugleramme/pull/179),
  [`c306346`](https://github.com/arnegiacomo/fugleramme/commit/c3063469133336a195b41146db237939930b5e4a))

- **assets**: Add Australian boobook ([#216](https://github.com/arnegiacomo/fugleramme/pull/216),
  [`c0e3723`](https://github.com/arnegiacomo/fugleramme/commit/c0e3723e9fcf37389bc91cc81e2dc010f55a6245))

- **assets**: Add Australian brown goshawk
  ([#223](https://github.com/arnegiacomo/fugleramme/pull/223),
  [`10f7a1f`](https://github.com/arnegiacomo/fugleramme/commit/10f7a1fdef5eb833e76987b1e27bfc11c251d578))

- **assets**: Add Australian bush thick-knee
  ([#171](https://github.com/arnegiacomo/fugleramme/pull/171),
  [`f578627`](https://github.com/arnegiacomo/fugleramme/commit/f57862784eda5147568be470bb1d6df727919913))

- **assets**: Add Australian channel-billed cuckoo
  ([#208](https://github.com/arnegiacomo/fugleramme/pull/208),
  [`3b8fe5e`](https://github.com/arnegiacomo/fugleramme/commit/3b8fe5eb12d57fc9d8f9fee98654887f27010217))

- **assets**: Add Australian garden sunbird
  ([#182](https://github.com/arnegiacomo/fugleramme/pull/182),
  [`a68a62b`](https://github.com/arnegiacomo/fugleramme/commit/a68a62b4a6344a732dcd805832128e5216a851ea))

- **assets**: Add Australian king-parrot
  ([#175](https://github.com/arnegiacomo/fugleramme/pull/175),
  [`61a0ef0`](https://github.com/arnegiacomo/fugleramme/commit/61a0ef01f890c968afcd23224209c7bc2fe37ede))

- **assets**: Add Australian musk lorikeet
  ([#189](https://github.com/arnegiacomo/fugleramme/pull/189),
  [`331e004`](https://github.com/arnegiacomo/fugleramme/commit/331e00472dd378e5a8bad7a3fdfc80d2e68323dc))

- **assets**: Add Australian noisy pitta
  ([#181](https://github.com/arnegiacomo/fugleramme/pull/181),
  [`ec6746b`](https://github.com/arnegiacomo/fugleramme/commit/ec6746b82d234b775eb32ce2d6f936a49bbc0a80))

- **assets**: Add Australian pied butcherbird
  ([#178](https://github.com/arnegiacomo/fugleramme/pull/178),
  [`25c8b88`](https://github.com/arnegiacomo/fugleramme/commit/25c8b88fca706a4a16648fc03cf30765ab906299))

- **assets**: Add Australian scaly-breasted lorikeet
  ([#190](https://github.com/arnegiacomo/fugleramme/pull/190),
  [`1ce823c`](https://github.com/arnegiacomo/fugleramme/commit/1ce823cd43820c2ae71d1b648ac8a22f6721da67))

- **assets**: Add Australian willie-wagtail
  ([#183](https://github.com/arnegiacomo/fugleramme/pull/183),
  [`22570f8`](https://github.com/arnegiacomo/fugleramme/commit/22570f8169ec9a9f54be472166c719b9d2acf2d4))

- **assets**: Add Nymphicus hollandicus ([#191](https://github.com/arnegiacomo/fugleramme/pull/191),
  [`8b7ebf0`](https://github.com/arnegiacomo/fugleramme/commit/8b7ebf0add9825003823d3ec128865e521d3cfae))

- **assets**: Add scaly-breasted munia ([#180](https://github.com/arnegiacomo/fugleramme/pull/180),
  [`9e9d5ed`](https://github.com/arnegiacomo/fugleramme/commit/9e9d5ed117bf4aa2ffd8f7acece7f4e67e4a41ee))

- **assets**: Add Sialia currucoides ([#176](https://github.com/arnegiacomo/fugleramme/pull/176),
  [`b182acc`](https://github.com/arnegiacomo/fugleramme/commit/b182acced80ab4ccc86f953ba71dd2b43bb7a75a))

- **assets**: Add six south African birds
  ([#200](https://github.com/arnegiacomo/fugleramme/pull/200),
  [`448f1d4`](https://github.com/arnegiacomo/fugleramme/commit/448f1d40071e6e9534d77c969a2a495abb200f4d))

- **assets**: Add Tachycineta thalassina asset
  ([#224](https://github.com/arnegiacomo/fugleramme/pull/224),
  [`9c3c5b5`](https://github.com/arnegiacomo/fugleramme/commit/9c3c5b503bf410b8d1eeb16c61fe544fdaf1bfa7))

- **assets**: Add Torresian crow ([#222](https://github.com/arnegiacomo/fugleramme/pull/222),
  [`c590922`](https://github.com/arnegiacomo/fugleramme/commit/c590922b8a3126ccbb52d3c4f4f7fab6029ed956))

- **assets**: Deepen 51 washed-out classic plates
  ([`6f8549a`](https://github.com/arnegiacomo/fugleramme/commit/6f8549aa18a3b3a5f75d9d76eda4230e624cfc59))

- **assets**: Recut the Gould mallard
  ([`923dc87`](https://github.com/arnegiacomo/fugleramme/commit/923dc87d5fd3cee2778d751e9bb401f828f63fd9))

- **assets**: Recut Troglodytes troglodytes and Regulus satrapa at higher resolution
  ([`6332561`](https://github.com/arnegiacomo/fugleramme/commit/63325612a4b96b2b98d15f3c5d7a4e97d468fbc1))

- **assets**: Retone the Gould mallard to match the style
  ([`a5526c4`](https://github.com/arnegiacomo/fugleramme/commit/a5526c40c9c5296e81553ac8e33a7d95eb11982c))

- **ci**: #141 don't fail the image build on a failed cache write
  ([`9904332`](https://github.com/arnegiacomo/fugleramme/commit/9904332eef73156fc958af9227f49954b6ca8358))

- **ci**: Comment "released in" on shipped PRs and closed issues
  ([`a6d1a43`](https://github.com/arnegiacomo/fugleramme/commit/a6d1a43bfeee78739ce402c8084ed37affe60df0))

- **platereview**: Drag to mark a spot and comment on it
  ([`9712c3d`](https://github.com/arnegiacomo/fugleramme/commit/9712c3d43eb8c2234d5d479a95e8b4f1bdee104d))

- **platereview**: Tone down the deepen grade's saturation
  ([`83dbbca`](https://github.com/arnegiacomo/fugleramme/commit/83dbbcafab411686699fd8f66194f61cbbbcb9b3))

- **release**: Cut releases by hand and install the latest release
  ([`9d78b9a`](https://github.com/arnegiacomo/fugleramme/commit/9d78b9a8641ba34fbe801d544e142da26f6a24fe))

- **tools**: Add fade to the plate cutter
  ([#214](https://github.com/arnegiacomo/fugleramme/pull/214),
  [`7b30fc2`](https://github.com/arnegiacomo/fugleramme/commit/7b30fc27f024ceee998b67517ca86d9da66ad24f))

### Documentation

- #146 add eryon to showcase ([#218](https://github.com/arnegiacomo/fugleramme/pull/218),
  [`579f198`](https://github.com/arnegiacomo/fugleramme/commit/579f198e00db4ddf49fa80a634b499424a575b8e))

- Cover whole plates, colour and paper inside the outline
  ([`df6bb2a`](https://github.com/arnegiacomo/fugleramme/commit/df6bb2a21cd6906ec2011826498296ef688d10b5))

- Link AvianVisitors kits
  ([`922b43c`](https://github.com/arnegiacomo/fugleramme/commit/922b43c5560ecdc067f94adbb6edbe6f764d8279))

- Link projects built on fugleramme
  ([`f60f42a`](https://github.com/arnegiacomo/fugleramme/commit/f60f42a71b5aa4fce5686c6f5479686bfa626d02))

- Point first-time contributors at a PR walkthrough
  ([`bfdf0e7`](https://github.com/arnegiacomo/fugleramme/commit/bfdf0e7c2d983d8cf40f28b1533bd5f6e68e3076))

- Point first-time contributors to good first issues
  ([`c97f2cc`](https://github.com/arnegiacomo/fugleramme/commit/c97f2ccdb0a93c122042b50fb7601545aeccd830))

- Prune agent docs
  ([`c871537`](https://github.com/arnegiacomo/fugleramme/commit/c871537d9c38e32c19d0eed848323885c72a7fb6))

- **showcase**: Add a frame in Mississippi, shared by Orin
  ([`9724145`](https://github.com/arnegiacomo/fugleramme/commit/97241454d73f19c325189d634d72aaa599dc37a6))

- **showcase**: Add a frame in Vienna, shared by @jds3d in #151
  ([`1b5d002`](https://github.com/arnegiacomo/fugleramme/commit/1b5d0021c67b57d7ce7361f265d57abec10b2065))

### Features

- #185 add spotlight mode to the collage
  ([`a8fe3df`](https://github.com/arnegiacomo/fugleramme/commit/a8fe3df14b6c03bed584742a21a3a3be828b0e41))

- Mark birds new to the station with an asterisk
  ([`9923749`](https://github.com/arnegiacomo/fugleramme/commit/9923749f21bdf3fc7b3e370355efdb64e9fe7263))

- **admin**: Add a reboot button
  ([`fdb5f74`](https://github.com/arnegiacomo/fugleramme/commit/fdb5f74493622965a44c661768db1ee8001a49a6))

### Testing

- Require shipped birds to be at least 600 px on their long side
  ([`bf8010a`](https://github.com/arnegiacomo/fugleramme/commit/bf8010a038fa49825bc1d87a086073b7134cc83f))


## v0.26.0 (2026-09-28)

### Chores

- Add CODEOWNERS so PRs request my review
  ([`f31aa96`](https://github.com/arnegiacomo/fugleramme/commit/f31aa966fa93ebc3770f4b1b7e7a4d097206d355))

- **assets**: #33 add 3 variants of Anna's Hummingbird
  ([#165](https://github.com/arnegiacomo/fugleramme/pull/165),
  [`c690191`](https://github.com/arnegiacomo/fugleramme/commit/c6901913ce4d4d1dcd7085a1f1b61f86069dc2bb))

- **assets**: #33 add 8 southwest Idaho birds
  ([#155](https://github.com/arnegiacomo/fugleramme/pull/155),
  [`89b45d3`](https://github.com/arnegiacomo/fugleramme/commit/89b45d335890f953db99883202ff85b4a6b5e33a))

- **assets**: #33 add Anna's Hummingbird
  ([#165](https://github.com/arnegiacomo/fugleramme/pull/165),
  [`c690191`](https://github.com/arnegiacomo/fugleramme/commit/c6901913ce4d4d1dcd7085a1f1b61f86069dc2bb))

- **assets**: #33 add Canyon Wren and Spotted Towhee
  ([#157](https://github.com/arnegiacomo/fugleramme/pull/157),
  [`55f1d5d`](https://github.com/arnegiacomo/fugleramme/commit/55f1d5dca1c77840571c82bdf6ad4063226d5a24))

- **assets**: #33 add Chestnut-backed Chickadees
  ([#163](https://github.com/arnegiacomo/fugleramme/pull/163),
  [`fdccb43`](https://github.com/arnegiacomo/fugleramme/commit/fdccb4330c0f496b7190aa68e5e35aae1d37e27d))

- **assets**: #33 add Hairy Woodpecker variant
  ([#164](https://github.com/arnegiacomo/fugleramme/pull/164),
  [`8234722`](https://github.com/arnegiacomo/fugleramme/commit/8234722c47b47ef275e53c053d44f1af77a0ee9c))

- **assets**: #44 add 11 European species
  ([#160](https://github.com/arnegiacomo/fugleramme/pull/160),
  [`81fffae`](https://github.com/arnegiacomo/fugleramme/commit/81fffae479062fa05addb11fb78d24e0338bf69c))

- **assets**: Add 2 Australian sacred kingfisher variants
  ([#168](https://github.com/arnegiacomo/fugleramme/pull/168),
  [`3ded976`](https://github.com/arnegiacomo/fugleramme/commit/3ded976dff54f106ad8b9c07dd1b200ddc5c5f4c))

- **assets**: Add 5 Shenzhen birds
  ([`b8b667d`](https://github.com/arnegiacomo/fugleramme/commit/b8b667d1a85f9e4cf974cf194eea9c6629efb308))

- **assets**: Add 6 Shenzhen birds
  ([`578d7b1`](https://github.com/arnegiacomo/fugleramme/commit/578d7b16b0b0f887686442cc73e82cf97014b14a))

- **assets**: Add 6 South African species
  ([#158](https://github.com/arnegiacomo/fugleramme/pull/158),
  [`18863a2`](https://github.com/arnegiacomo/fugleramme/commit/18863a2be78add61a9945799be2c7305ce11d2c3))

- **assets**: Add australasian figbird ([#172](https://github.com/arnegiacomo/fugleramme/pull/172),
  [`2d2c134`](https://github.com/arnegiacomo/fugleramme/commit/2d2c13482a251bc1dafc2d5d8511203562d3c0e8))

- **assets**: Add Australian buff-banded rail
  ([#173](https://github.com/arnegiacomo/fugleramme/pull/173),
  [`b163e49`](https://github.com/arnegiacomo/fugleramme/commit/b163e49cfedc4ab2fb600120d694078e5e39e0b1))

- **assets**: Add Australian sacred kingfisher
  ([#168](https://github.com/arnegiacomo/fugleramme/pull/168),
  [`3ded976`](https://github.com/arnegiacomo/fugleramme/commit/3ded976dff54f106ad8b9c07dd1b200ddc5c5f4c))

- **assets**: Add Pacific Koel ([#162](https://github.com/arnegiacomo/fugleramme/pull/162),
  [`8531d84`](https://github.com/arnegiacomo/fugleramme/commit/8531d8402d1d8a1e769b7f7d5678f26cf9b8a93b))

- **assets**: Add Red-Tailed Black Cockatoo
  ([#167](https://github.com/arnegiacomo/fugleramme/pull/167),
  [`4c52503`](https://github.com/arnegiacomo/fugleramme/commit/4c52503b0cdc14730e1fdad71d4ba717c924874e))

- **assets**: Merge source keys into one per author
  ([`e476a8c`](https://github.com/arnegiacomo/fugleramme/commit/e476a8c2a9b6a5661939b6757fdf7341d6555d6b))

- **platereview**: Deepen washed-out cuts in finish.py
  ([`97540e7`](https://github.com/arnegiacomo/fugleramme/commit/97540e77263063c93a078de15242e2dcdbc2aadc))

- **render**: #138 tone the panel's paper so white birds read on e-ink
  ([`97c392d`](https://github.com/arnegiacomo/fugleramme/commit/97c392d22b60d8f8b697e58b2363a3f781f27401))

### Documentation

- Ask for small artwork PRs and drop the manual preview
  ([`eeec29b`](https://github.com/arnegiacomo/fugleramme/commit/eeec29bf558be3a93af062516e20c4cbe70dcfaa))

- Refresh the art count and regional coverage
  ([`3fdc4c4`](https://github.com/arnegiacomo/fugleramme/commit/3fdc4c4ba2726b000fe03e7de08660a434958adc))

- **showcase**: Add a frame in London, shared by @katebevan in #146
  ([`0cb4f3d`](https://github.com/arnegiacomo/fugleramme/commit/0cb4f3d8ef29be519f8ac39670344aa24816a070))

- **species**: Sort by how common a bird is and link Wikipedia
  ([`952a33b`](https://github.com/arnegiacomo/fugleramme/commit/952a33badbaaf096419755f96e0a1e8875df5879))

### Features

- Add a numbered key as a way to show the collage's names
  ([`b5d431a`](https://github.com/arnegiacomo/fugleramme/commit/b5d431a9bdb38e4c4ff390adb7cf6eec57ec5d04))


## v0.25.1 (2026-09-25)

### Bug Fixes

- **render**: Level each halo against its own paper, not a pale outline
  ([`3db6497`](https://github.com/arnegiacomo/fugleramme/commit/3db6497f9630067ba9b0b5b33859a5a5e9f08c4f))

- **render**: Nestle birds half as deep now that halos are thin
  ([`cf5b932`](https://github.com/arnegiacomo/fugleramme/commit/cf5b932d300994699a79fae7f47cca65f199d4c9))

### Chores

- **admin**: Dim name settings while names are off
  ([`7767d65`](https://github.com/arnegiacomo/fugleramme/commit/7767d65d66a65f80781e347a961f19bfffdcac4d))

- **assets**: #33 add Poecile atricapillus, found by @brombomb in #102
  ([`a432550`](https://github.com/arnegiacomo/fugleramme/commit/a4325506e3c6da89956362c2d6d206603515681c))

- **assets**: Add andropadus importunus, burhinus capensis, colius striatus, columba guinea, lybius
  torquatus, pternistis swainsonii, trachyphonus vaillantii
  ([#153](https://github.com/arnegiacomo/fugleramme/pull/153),
  [`441c931`](https://github.com/arnegiacomo/fugleramme/commit/441c9314bfe3a11312da7e99fb68265c28f66064))

- **assets**: Add dryocopus pileatus, leuconotopicus villosus, archilochus colubris
  ([#152](https://github.com/arnegiacomo/fugleramme/pull/152),
  [`0973ca2`](https://github.com/arnegiacomo/fugleramme/commit/0973ca25d1106d47b3b04895bc64c53294602986))

- **assets**: Add fourteen Australian birds
  ([#124](https://github.com/arnegiacomo/fugleramme/pull/124),
  [`006e323`](https://github.com/arnegiacomo/fugleramme/commit/006e323e606bd4e11774265f0a604826807175ec))

- **assets**: Add Keulemans blue tit
  ([`dbd406c`](https://github.com/arnegiacomo/fugleramme/commit/dbd406c76348a305386d8e702b85348554a21502))

- **assets**: Add more Southern African species
  ([#153](https://github.com/arnegiacomo/fugleramme/pull/153),
  [`441c931`](https://github.com/arnegiacomo/fugleramme/commit/441c9314bfe3a11312da7e99fb68265c28f66064))

- **assets**: Trim 100 more classic halos, re-tone six rims and add a Temminck's stint
  ([`434e86f`](https://github.com/arnegiacomo/fugleramme/commit/434e86f9e39595445bd7a908da78e9422ff46c75))

- **ci**: Add artwork PR previews
  ([`637ac63`](https://github.com/arnegiacomo/fugleramme/commit/637ac63dd43119f706883812bdc2fe8b0c76c372))

- **tools**: #135 add agent-based plate cut skill and review tooling
  ([#139](https://github.com/arnegiacomo/fugleramme/pull/139),
  [`e10019c`](https://github.com/arnegiacomo/fugleramme/commit/e10019c5cc2711cb1af28d2767e7afbfc77e6beb))

- **tools**: Let plate-review gaps tone painted ground a perch encloses
  ([`cc1faa4`](https://github.com/arnegiacomo/fugleramme/commit/cc1faa4321c1e90782508a7b2b40e7879ed84dab))

- **tools**: Show the cut-out itself in the plate-review page
  ([`8c75ce8`](https://github.com/arnegiacomo/fugleramme/commit/8c75ce820f7aed3e4715937f6d06a009913c27a6))

### Documentation

- #154 add the empty-environment recovery to troubleshooting
  ([`d4a0cb6`](https://github.com/arnegiacomo/fugleramme/commit/d4a0cb6bdf1290ba2795277a6340afa5897c9bb1))

- Add Plate197 to similar projects
  ([`2b0b0a6`](https://github.com/arnegiacomo/fugleramme/commit/2b0b0a6cea873c216047ce8ba2db4fb55266e85f))

- Rearrange and reword readme
  ([`04ff2ad`](https://github.com/arnegiacomo/fugleramme/commit/04ff2ada610e754230ce54b6a0e1fab0b3014abb))


## v0.25.0 (2026-09-23)

### Chores

- **assets**: #33 add 13 Idaho species from Audubon plates
  ([#135](https://github.com/arnegiacomo/fugleramme/pull/135),
  [`e97dc8c`](https://github.com/arnegiacomo/fugleramme/commit/e97dc8c4391f8970224526b3c666319388b86624))

- **assets**: Add 5 NA birds ([#144](https://github.com/arnegiacomo/fugleramme/pull/144),
  [`552bf79`](https://github.com/arnegiacomo/fugleramme/commit/552bf7967ce1bec335db1afec9cbd4dccdee2ad8))

- **assets**: Add quiscalus quiscula ([#149](https://github.com/arnegiacomo/fugleramme/pull/149),
  [`d781ea0`](https://github.com/arnegiacomo/fugleramme/commit/d781ea0685074c708100563f33bf50eef83658b4))

- **assets**: Add six approved Australian birds
  ([#148](https://github.com/arnegiacomo/fugleramme/pull/148),
  [`1dcaa91`](https://github.com/arnegiacomo/fugleramme/commit/1dcaa91090e16daa6cbecbd3a9dea7592ef8f52f))

### Documentation

- #115 add the showcase of public frames
  ([`5c37eac`](https://github.com/arnegiacomo/fugleramme/commit/5c37eac8ae85eadb31c7393c89cb0fe433688bbd))

- #147 add the macOS wallpaper script and screens
  ([`3b50a83`](https://github.com/arnegiacomo/fugleramme/commit/3b50a839b0f70c98d5f7c07fe3224df2e011568d))

- Add a Screens page with the Samsung Frame TV sync
  ([`dfa36e1`](https://github.com/arnegiacomo/fugleramme/commit/dfa36e1f2c605d26c15b0b91f4846f5b2e3c1e8c))

- Add the GOSIM Spotlight Shenzhen 2026 callout
  ([`c4dd4e5`](https://github.com/arnegiacomo/fugleramme/commit/c4dd4e5f8a942df4dc72f71fce0ee6a9ccfb28e5))

- Point hardware links at Pimoroni through the affiliate code
  ([`35ce259`](https://github.com/arnegiacomo/fugleramme/commit/35ce259ec9881cf3378bcde58099e74e212d1a99))

- Show the showcase frames as a grid of live collages
  ([`cef6a35`](https://github.com/arnegiacomo/fugleramme/commit/cef6a3516dd6cde53ce1b178b86dbccc2aa0554d))

### Features

- #147 give the web view its own shape
  ([`bb92104`](https://github.com/arnegiacomo/fugleramme/commit/bb9210406bda9bfc9ceac09ef89d137e352f1c1b))


## v0.24.0 (2026-09-21)

### Chores

- Drop the ignore rules for the deleted scrape folders
  ([`0560563`](https://github.com/arnegiacomo/fugleramme/commit/0560563b21c809a2746378fee5939fe29c963eaa))

- Ignore .claude/
  ([`aa652ec`](https://github.com/arnegiacomo/fugleramme/commit/aa652ec791ba47097afa751b0d2f9b7e3bb979e6))

- Rebox callipepla-californica
  ([`89389c5`](https://github.com/arnegiacomo/fugleramme/commit/89389c57984d50aab012b713381dd53def4faf43))

- **assets**: #121 repaint the halo rim on seven more corrupted plates
  ([`8821518`](https://github.com/arnegiacomo/fugleramme/commit/882151876883908915b93ed174cd8df1f5e0bd59))

- **assets**: #33 - add Galucidium gnoma
  ([#132](https://github.com/arnegiacomo/fugleramme/pull/132),
  [`d41cbd1`](https://github.com/arnegiacomo/fugleramme/commit/d41cbd160bb1a42662f5f4314c99be613077e8c9))

- **assets**: #33 - Added Athene cunicularia
  ([#128](https://github.com/arnegiacomo/fugleramme/pull/128),
  [`4e59844`](https://github.com/arnegiacomo/fugleramme/commit/4e59844a90bef20bc35203f7738bc0c9632f4510))

- **assets**: #33 add 5 North American species (Audubon classic plates)
  ([#105](https://github.com/arnegiacomo/fugleramme/pull/105),
  [`8a36eb4`](https://github.com/arnegiacomo/fugleramme/commit/8a36eb47e231effbb14919fe0099f244d9af291b))

- **assets**: #33 Add Aegolius acadicus ([#129](https://github.com/arnegiacomo/fugleramme/pull/129),
  [`bcd27b6`](https://github.com/arnegiacomo/fugleramme/commit/bcd27b6bf2e2709f24539b556006584d9418ae28))

- **assets**: #33 add junco-hyemalis-3, junco-hyemalis-4 and rework callipepla-californica
  ([#123](https://github.com/arnegiacomo/fugleramme/pull/123),
  [`afc5f8d`](https://github.com/arnegiacomo/fugleramme/commit/afc5f8dab0bb397957e8b5d74c9828b97dec5756))

- **assets**: #44 Add phylloscopus humei
  ([#126](https://github.com/arnegiacomo/fugleramme/pull/126),
  [`7fb4a7d`](https://github.com/arnegiacomo/fugleramme/commit/7fb4a7db44b51e2460165c5f4f79e34c7e3dce13))

- **assets**: Add bird megascops-asio ([#142](https://github.com/arnegiacomo/fugleramme/pull/142),
  [`6fe12a0`](https://github.com/arnegiacomo/fugleramme/commit/6fe12a0e7de5fde10019f664eba943836b47010e))

- **assets**: Add bombycilla-cedrorum ([#137](https://github.com/arnegiacomo/fugleramme/pull/137),
  [`1f983e2`](https://github.com/arnegiacomo/fugleramme/commit/1f983e2d48e850c71f4ff11ba21acd444a7efc08))

- **assets**: Add Southern African species
  ([#136](https://github.com/arnegiacomo/fugleramme/pull/136),
  [`2c749ae`](https://github.com/arnegiacomo/fugleramme/commit/2c749ae2cbf4133cbdb97643ade2c795b428463a))

- **assets**: Edit for Buteo jamaicensis to remove discolored halo around the asset
  ([#130](https://github.com/arnegiacomo/fugleramme/pull/130),
  [`0063396`](https://github.com/arnegiacomo/fugleramme/commit/006339696a04c54e675fb25c01f027cf0e81164e))

- **render**: Fade the halo levelling out at the band's edge
  ([`2c7b1ec`](https://github.com/arnegiacomo/fugleramme/commit/2c7b1ec8db8cf85d8c82ceef767cd628a532b70c))

- **tools**: Bird_box takes plates by path
  ([#131](https://github.com/arnegiacomo/fugleramme/pull/131),
  [`75d5cb1`](https://github.com/arnegiacomo/fugleramme/commit/75d5cb10bb34d7fcb9ddf9ea8cc015d857fa3b46))

### Features

- #52 optional sign-in for the admin page
  ([`507c88f`](https://github.com/arnegiacomo/fugleramme/commit/507c88f8acc8b5691b1b16399675165c06806cea))

### Testing

- #131 hold every bird box to the crop it was drawn on
  ([#131](https://github.com/arnegiacomo/fugleramme/pull/131),
  [`75d5cb1`](https://github.com/arnegiacomo/fugleramme/commit/75d5cb10bb34d7fcb9ddf9ea8cc015d857fa3b46))

- Hold every bird box to the crop it was drawn on
  ([#131](https://github.com/arnegiacomo/fugleramme/pull/131),
  [`75d5cb1`](https://github.com/arnegiacomo/fugleramme/commit/75d5cb10bb34d7fcb9ddf9ea8cc015d857fa3b46))


## v0.23.0 (2026-09-19)

### Chores

- **assets**: #113 add a bird box for every classic plate
  ([`c474af7`](https://github.com/arnegiacomo/fugleramme/commit/c474af7fae15f08ab646394cfae661b8e5f6cb93))

- **assets**: #121 repaint the halo rim on sixteen corrupted plates
  ([`8cc5fdc`](https://github.com/arnegiacomo/fugleramme/commit/8cc5fdc8c4035105b34cd0976748ca3dd196474e))

- **assets**: Add baeolophus bicolor ([#120](https://github.com/arnegiacomo/fugleramme/pull/120),
  [`11b54d2`](https://github.com/arnegiacomo/fugleramme/commit/11b54d2884a857702284d1e3fc2629b6c655bc79))

- **tools**: #113 add the bird box editor and detector
  ([`287f659`](https://github.com/arnegiacomo/fugleramme/commit/287f6591a2395db7cf93ea10b1083a76d617bb89))

- **tools**: #121 fix soft edge handling in add-bird
  ([`ed806c1`](https://github.com/arnegiacomo/fugleramme/commit/ed806c16c8b9cd2902c6c3701fac7c89d989812f))

- **tools**: #121 resize cut-outs on float planes, keep the soft edge its colour
  ([`ed806c1`](https://github.com/arnegiacomo/fugleramme/commit/ed806c16c8b9cd2902c6c3701fac7c89d989812f))

### Documentation

- #113 document the bird box step
  ([`17dd735`](https://github.com/arnegiacomo/fugleramme/commit/17dd7358bb69826997b4dd4b77c8414d1417957e))

- **artwork**: #121 trim the resampling note to the constraint
  ([`ed806c1`](https://github.com/arnegiacomo/fugleramme/commit/ed806c16c8b9cd2902c6c3701fac7c89d989812f))

### Features

- #113 size birds by the bird box in their plate
  ([`b39cd03`](https://github.com/arnegiacomo/fugleramme/commit/b39cd035e5ffd1c5a6d42f556aa761276daf966b))

### Testing

- #113 hold geometry.json and the plates to each other
  ([`37b224f`](https://github.com/arnegiacomo/fugleramme/commit/37b224f27424b28a931388a4d81e3d4f0aa085cb))


## v0.22.2 (2026-09-18)

### Bug Fixes

- Shut down on SIGINT or SIGTERM ([#117](https://github.com/arnegiacomo/fugleramme/pull/117),
  [`24a827a`](https://github.com/arnegiacomo/fugleramme/commit/24a827a1bc737aceaf27d07e9ad7c67f17910f3c))

### Chores

- Ask for a preview in the artwork PR template
  ([`279403c`](https://github.com/arnegiacomo/fugleramme/commit/279403c6c430e32372ad5be1b0db78cec8e1eded))

- **assets**: #33 - Added Bubo virginianus
  ([#109](https://github.com/arnegiacomo/fugleramme/pull/109),
  [`71461dc`](https://github.com/arnegiacomo/fugleramme/commit/71461dc7c70d0a98f07add87ecffb6bc41266b67))

- **assets**: #33 add Cassin's female and male Haemorhous mexicanus
  ([#111](https://github.com/arnegiacomo/fugleramme/pull/111),
  [`b36d3f8`](https://github.com/arnegiacomo/fugleramme/commit/b36d3f83f440501f5749cc322794066f4011eddb))

- **assets**: #33 add Haemorhous mexicanus
  ([#111](https://github.com/arnegiacomo/fugleramme/pull/111),
  [`b36d3f8`](https://github.com/arnegiacomo/fugleramme/commit/b36d3f83f440501f5749cc322794066f4011eddb))

- **assets**: #33 add Junco hyemalis, Spinus psaltria, Callipepla californica, Piranga ludoviciana,
  Pheucticus melanocephalus, Hesperiphona vespertina
  ([#114](https://github.com/arnegiacomo/fugleramme/pull/114),
  [`11a6649`](https://github.com/arnegiacomo/fugleramme/commit/11a664961d3149ed447bb82deadcd2e52681b8a0))

- **assets**: #33 add Junco hyemalis, Spinus psaltria, Callipepla ca…
  ([#114](https://github.com/arnegiacomo/fugleramme/pull/114),
  [`11a6649`](https://github.com/arnegiacomo/fugleramme/commit/11a664961d3149ed447bb82deadcd2e52681b8a0))

- **assets**: #33 add Pica hudsonia, Colaptes auratus, Agelaius phoeniceus
  ([#112](https://github.com/arnegiacomo/fugleramme/pull/112),
  [`266a76a`](https://github.com/arnegiacomo/fugleramme/commit/266a76a0ca7c70cd0652ad5de55dfb517ca36a08))

- **assets**: Add Buteo jamaicensis, add Fuertes to Attribution.md
  ([#104](https://github.com/arnegiacomo/fugleramme/pull/104),
  [`7cd52a8`](https://github.com/arnegiacomo/fugleramme/commit/7cd52a84134d9bedc59ece15fe03a7b851e09508))

- **assets**: Add melospiza melodia ([#106](https://github.com/arnegiacomo/fugleramme/pull/106),
  [`4b3d5a5`](https://github.com/arnegiacomo/fugleramme/commit/4b3d5a59691e29deafb3ca3edf5d1204ecf97267))

- **assets**: Add zenaida macroura ([#107](https://github.com/arnegiacomo/fugleramme/pull/107),
  [`d6baeef`](https://github.com/arnegiacomo/fugleramme/commit/d6baeef3bc7209e43c18476a17112aa494288808))

- **assets**: Drop four plates that duplicate another cut
  ([`362284a`](https://github.com/arnegiacomo/fugleramme/commit/362284afee7833c4c2a98e4caa8f663e30e948fd))

- **detector**: Follow the host timezone instead of pinning Europe/Oslo
  ([#110](https://github.com/arnegiacomo/fugleramme/pull/110),
  [`a3d0b06`](https://github.com/arnegiacomo/fugleramme/commit/a3d0b066f79b1bb2ad7867603e8371daa9a9aa89))

### Documentation

- **species**: Filter the species list by country and state
  ([#103](https://github.com/arnegiacomo/fugleramme/pull/103),
  [`3645bc7`](https://github.com/arnegiacomo/fugleramme/commit/3645bc7c9b4574e40c45187d91a6ee2aeba4ff41))

### Refactoring

- **render**: Hardcode the paper grain's seed
  ([`b5e60b7`](https://github.com/arnegiacomo/fugleramme/commit/b5e60b758dde3b5fa51be475870aa27af257d845))

### Testing

- Guard against a plate shipping twice under two species
  ([`7314afa`](https://github.com/arnegiacomo/fugleramme/commit/7314afa0144a23e236ecd492cf30d28d4ff55a43))


## v0.22.1 (2026-09-17)

### Bug Fixes

- **assets**: Recut the 50 widest classic halos
  ([`eb2defe`](https://github.com/arnegiacomo/fugleramme/commit/eb2defeb012266cb34dff474d2b443479fb59314))

### Chores

- #60 continue the page's paper around the kiosk
  ([`780e717`](https://github.com/arnegiacomo/fugleramme/commit/780e717fea8ae3cc7d9d5a3a93dcb0157d7494cb))

- Add Buteo Lineatus and Piranga rubra ([#93](https://github.com/arnegiacomo/fugleramme/pull/93),
  [`12ac437`](https://github.com/arnegiacomo/fugleramme/commit/12ac437ce1b6bbc0bf71b487c9f48d51be2dd3b5))

- **admin**: Snapshot forms after syncMode so a fresh page is never dirty
  ([`9c3c798`](https://github.com/arnegiacomo/fugleramme/commit/9c3c798fdaf94895a6c16443437ab408e08d1dbb))

- **assets**: #33 add Dryobates pubescens ([#92](https://github.com/arnegiacomo/fugleramme/pull/92),
  [`9c31267`](https://github.com/arnegiacomo/fugleramme/commit/9c31267006343f6daa9e5889dd5949f09006c1a6))

- **assets**: #33 Add Pheucticus ludovicianus
  ([#99](https://github.com/arnegiacomo/fugleramme/pull/99),
  [`347476f`](https://github.com/arnegiacomo/fugleramme/commit/347476fd298846545ac8876295df7b4e3d860e26))

- **assets**: #33 Add Sialia sialis ([#98](https://github.com/arnegiacomo/fugleramme/pull/98),
  [`6f800d7`](https://github.com/arnegiacomo/fugleramme/commit/6f800d7d71e0cb03c0b7c09288eafda5c1e6870f))

- **assets**: #33 add thryothorus ludovicianus
  ([#101](https://github.com/arnegiacomo/fugleramme/pull/101),
  [`50a710d`](https://github.com/arnegiacomo/fugleramme/commit/50a710d5fb66f7f1687a52b840d56233c73aa536))

- **assets**: Add Anthus hodgsoni ([#95](https://github.com/arnegiacomo/fugleramme/pull/95),
  [`aa08230`](https://github.com/arnegiacomo/fugleramme/commit/aa08230f2b1ceeb7577aa3b0da9090975e635988))

- **render**: Cloudier paper and halos levelled to the page
  ([`bd19e6b`](https://github.com/arnegiacomo/fugleramme/commit/bd19e6b0602dea7af3c7c53690767db02681b814))

- **web**: Crossfade between kiosk pages
  ([`6c8d568`](https://github.com/arnegiacomo/fugleramme/commit/6c8d568e195b5e12e61768fad33e258354ad741b))

- **web**: Say the kiosk needs JavaScript
  ([`857fd2f`](https://github.com/arnegiacomo/fugleramme/commit/857fd2f555c240911ec0b2e741499f1bf38761bd))

### Documentation

- Add searchable species coverage page
  ([`120e3b1`](https://github.com/arnegiacomo/fugleramme/commit/120e3b15147d0e0e4d52a84c029385cd4e9c7c0f))

- Count only species in the species badge
  ([`34d03e9`](https://github.com/arnegiacomo/fugleramme/commit/34d03e999ca8439ffcf11364cf78834c2cbf6a4a))

- Credit Fuse.js in the licence list
  ([`891f727`](https://github.com/arnegiacomo/fugleramme/commit/891f727c4ac8243fc208e3e31baa5e543169cfc4))

- Fade or round a cut branch instead of a flat cut
  ([`1423668`](https://github.com/arnegiacomo/fugleramme/commit/1423668dcab119e372c45ea93dc54154d1352a78))

- Fix and feat are a decision to ship a version
  ([`7ed9f44`](https://github.com/arnegiacomo/fugleramme/commit/7ed9f44e409405ad239c0d820e875c04c1445f02))


## v0.22.0 (2026-09-16)

### Bug Fixes

- **admin**: Keep the preview box the page's shape across a render
  ([`6425558`](https://github.com/arnegiacomo/fugleramme/commit/64255588e292d0240c379fe270c9771ccff1d04d))

### Chores

- **assets**: #33 add Dumetella carolinensis
  ([#91](https://github.com/arnegiacomo/fugleramme/pull/91),
  [`051aa85`](https://github.com/arnegiacomo/fugleramme/commit/051aa851760779a599886ea67d481384f201b8a7))

### Documentation

- #47 describe the layout and margin settings
  ([`8797d22`](https://github.com/arnegiacomo/fugleramme/commit/8797d2250724e51b7ed6377d9db3424e4f8805a0))

### Features

- #47 choose how the collage packs its birds
  ([`80ba0d9`](https://github.com/arnegiacomo/fugleramme/commit/80ba0d94c0ceb71c3c9bffe6ea327a0a643431d6))

- #47 make the page margin a setting
  ([`7ec71b7`](https://github.com/arnegiacomo/fugleramme/commit/7ec71b72dad938aa24163e1c752d4a52d1b10317))

- #47 nestle birds twice as far into each other's halos
  ([`2b511a2`](https://github.com/arnegiacomo/fugleramme/commit/2b511a2bb1acb3afacd8779e5edbb9bb671a1ee8))

- #47 shade what a mat would cover while the margin is dragged
  ([`41c6b91`](https://github.com/arnegiacomo/fugleramme/commit/41c6b91df788f9df15b4c563274e345570942c06))


## v0.21.4 (2026-09-16)

### Bug Fixes

- **api**: #89 read a species summary stamped without a UTC offset
  ([`859fd4f`](https://github.com/arnegiacomo/fugleramme/commit/859fd4f15cd7be20819db4f15e3a6189fde2028e))

### Chores

- **assets**: #44 add Apus pallidus
  ([`f86a04f`](https://github.com/arnegiacomo/fugleramme/commit/f86a04f4aa74f0ca4ef85c0c25077380bdd7c6fa))

- **assets**: #44 add Certhia brachydactyla
  ([#90](https://github.com/arnegiacomo/fugleramme/pull/90),
  [`770f5e4`](https://github.com/arnegiacomo/fugleramme/commit/770f5e48db4f34115c64a8930d4dc3f1329d983e))

- **assets**: #44 add Corvus corone ([#81](https://github.com/arnegiacomo/fugleramme/pull/81),
  [`39a6461`](https://github.com/arnegiacomo/fugleramme/commit/39a6461fd1e644ba9b3b97c81e43f47121dcf886))

- **assets**: #44 add Emberiza cirlus ([#83](https://github.com/arnegiacomo/fugleramme/pull/83),
  [`44191f2`](https://github.com/arnegiacomo/fugleramme/commit/44191f233bc34a65e01c32b6a08e50a7893ae533))

- **assets**: #44 add Galerida theklae ([#82](https://github.com/arnegiacomo/fugleramme/pull/82),
  [`ca0c496`](https://github.com/arnegiacomo/fugleramme/commit/ca0c4969abc44f2702419414d00bc34e0e11dfcb))

- **assets**: #44 add Iduna pallida and Iduna opaca
  ([`15331b6`](https://github.com/arnegiacomo/fugleramme/commit/15331b628c048720a53738e4d33220a347331411))

- **assets**: #44 split 16 stacked pairs into single-bird plates
  ([`a08e2e4`](https://github.com/arnegiacomo/fugleramme/commit/a08e2e4c808e99220e126f905794aa841e40c026))

- **assets**: Add Cyanocitta cristata ([#86](https://github.com/arnegiacomo/fugleramme/pull/86),
  [`2688e41`](https://github.com/arnegiacomo/fugleramme/commit/2688e4133d3039b7e9fe713e2830147a5e9e3366))

- **assets**: Add Melanerpes carolinus ([#88](https://github.com/arnegiacomo/fugleramme/pull/88),
  [`eed3927`](https://github.com/arnegiacomo/fugleramme/commit/eed39270841afc8299b5bfd613a68a1e45ca7047))

- **assets**: Add Sitta carolinensis ([#87](https://github.com/arnegiacomo/fugleramme/pull/87),
  [`043a0a5`](https://github.com/arnegiacomo/fugleramme/commit/043a0a55b4b6b240dbac2c507ee4dfacf20623a3))

### Documentation

- Add artwork and species count badges
  ([`12b4d91`](https://github.com/arnegiacomo/fugleramme/commit/12b4d9110b70749c194d4e9b40994e01cbcd9c84))

- Add Audubon Birds of America attribution
  ([#85](https://github.com/arnegiacomo/fugleramme/pull/85),
  [`e0cb10b`](https://github.com/arnegiacomo/fugleramme/commit/e0cb10bbf42e625ea7e278e4cd0411455a0cb280))

- Add featherframe and birdframe to similar projects
  ([`b6661f5`](https://github.com/arnegiacomo/fugleramme/commit/b6661f5e21142965a4e148a4131345812b4ed1b6))

- Credit inspirations and link related projects
  ([`b227896`](https://github.com/arnegiacomo/fugleramme/commit/b227896d5b926f3fc77e244d2e3caefae0ab5517))

- Link belkins-birdnet and note AvianVisitors' photo fallback
  ([`04a9503`](https://github.com/arnegiacomo/fugleramme/commit/04a950378f5821d9ad6019c790aa26bde4fbbad9))

- Update contact section
  ([`861933d`](https://github.com/arnegiacomo/fugleramme/commit/861933d1dbe8617b794e153a6203a94a17be7bd4))

### Testing

- Remove workstation-only priority list check
  ([`f77a975`](https://github.com/arnegiacomo/fugleramme/commit/f77a975bc53fe0bab779bc1ede69482db3ed2ebd))


## v0.21.3 (2026-09-14)

### Bug Fixes

- Trigger patch-release
  ([`eb0a503`](https://github.com/arnegiacomo/fugleramme/commit/eb0a50399532d9984682a5d311b281ce4d2a83c3))

### Chores

- **assets**: #44 add Cyanopica cyanus
  ([`0c5be6f`](https://github.com/arnegiacomo/fugleramme/commit/0c5be6f7fd7c6fee8e95d3118a2685082719e663))

- **assets**: #44 add Galerida cristata
  ([`6c9bffc`](https://github.com/arnegiacomo/fugleramme/commit/6c9bffcfd906d0a8932486222e26280ae071ea69))

- **assets**: #44 add Hippolais polyglotta and icterina
  ([`ecd992e`](https://github.com/arnegiacomo/fugleramme/commit/ecd992ecfd973a59535e29cdf086c5602f07dfbd))

- **assets**: #44 add Larus michahellis ([#80](https://github.com/arnegiacomo/fugleramme/pull/80),
  [`d8e1e2c`](https://github.com/arnegiacomo/fugleramme/commit/d8e1e2ceb3693016c29e687e08a8696d84c8e039))

- **assets**: #44 add Remiz pendulinus ([#79](https://github.com/arnegiacomo/fugleramme/pull/79),
  [`256d9af`](https://github.com/arnegiacomo/fugleramme/commit/256d9af64e3fa4d8d9cf62822734fd8a1fed4a5b))

- **assets**: Drop duplicate snow goose plate
  ([`c36630b`](https://github.com/arnegiacomo/fugleramme/commit/c36630b9adeda4291a630c877bd437d87810bf46))

- **assets**: Even out scan paper under 233 classic plates
  ([`64bf919`](https://github.com/arnegiacomo/fugleramme/commit/64bf9199f2a379bcb27165b05f4c370a7774b5c5))

- **assets**: Repull and recut 18 classic plates
  ([`f0575e3`](https://github.com/arnegiacomo/fugleramme/commit/f0575e36b46014304f8c47d909c6e3499c2d3767))

- **assets**: Repull and recut 5 more classic plates
  ([`7c7f347`](https://github.com/arnegiacomo/fugleramme/commit/7c7f347455c0fe7a6ed116496c48b97d926026dd))

### Testing

- Stop waiting out the serve loop's poll interval and a dead mDNS name
  ([`171d2cd`](https://github.com/arnegiacomo/fugleramme/commit/171d2cd3d6c06778a9c2381e5236335238061f63))


## v0.21.2 (2026-09-14)

### Bug Fixes

- **assets**: Add Aix galericulata ([#78](https://github.com/arnegiacomo/fugleramme/pull/78),
  [`3ba6fb3`](https://github.com/arnegiacomo/fugleramme/commit/3ba6fb3b81452e429db74e943195efc20a24ae2b))

### Chores

- **assets**: Add Aix galericulata ([#78](https://github.com/arnegiacomo/fugleramme/pull/78),
  [`3ba6fb3`](https://github.com/arnegiacomo/fugleramme/commit/3ba6fb3b81452e429db74e943195efc20a24ae2b))

- **assets**: Attribute works, not single plates
  ([`a08685c`](https://github.com/arnegiacomo/fugleramme/commit/a08685c41166de1737276af1cdbe26a2e124c673))

- **ci**: Gate the release on ci
  ([`7f48b10`](https://github.com/arnegiacomo/fugleramme/commit/7f48b103cd7faa0b29db25b4552dd658da9c78fd))

### Documentation

- #32 recommend the EM272Z1 and add a frame-only parts list
  ([`4313da2`](https://github.com/arnegiacomo/fugleramme/commit/4313da2c58d4a79f569e00d6a3dbecc2512bafd5))

- Add FAQ + contribution notice
  ([`712ec08`](https://github.com/arnegiacomo/fugleramme/commit/712ec08082247188fe3618373ccddd82678e72f4))

- Cut the repeated README sections and add status badges
  ([`9bcec87`](https://github.com/arnegiacomo/fugleramme/commit/9bcec875c490c8633a189feddbb711ca436d6c0d))

- Keep badge links from rendering a blue gap between them
  ([`42c2dd2`](https://github.com/arnegiacomo/fugleramme/commit/42c2dd2baddba39f89228c62ce4d7a92deb84d5b))

- Lead with what the frame actually is
  ([`e2d7af8`](https://github.com/arnegiacomo/fugleramme/commit/e2d7af8fcf64e4c95302f8fd4c1c6fbfd6c07bf9))

- Put the artwork numbers up front and fix the docs index
  ([`85a029b`](https://github.com/arnegiacomo/fugleramme/commit/85a029bd38b63be5e1f8fcdf853d42b9d2811265))


## v0.21.1 (2026-09-11)

### Bug Fixes

- #39 dispatch the image build from the release workflow
  ([`ca40a55`](https://github.com/arnegiacomo/fugleramme/commit/ca40a558e1e326bd1a45b92a3061396de6b0d650))


## v0.21.0 (2026-09-11)

### Chores

- #68 land artwork as chore, and expand the artwork docs
  ([`e06433f`](https://github.com/arnegiacomo/fugleramme/commit/e06433fe6bd307f43f353461642191f2a165c321))

### Documentation

- Split AGENTS.md into breadcrumbs and tighten the conventions
  ([`bca0326`](https://github.com/arnegiacomo/fugleramme/commit/bca0326d227c8ac86f8b812b844ce56959f6af2b))

### Features

- #39 ship a container image for the headless kiosk
  ([`b9c3741`](https://github.com/arnegiacomo/fugleramme/commit/b9c3741a5517a62b6b16c26205e64709d52d9f16))

### Performance Improvements

- #39 ship artwork as WebP
  ([`b704ba2`](https://github.com/arnegiacomo/fugleramme/commit/b704ba259ee5af4d6c7a970aa2450fd11d48089c))


## v0.20.2 (2026-09-11)

### Bug Fixes

- **asset**: Add Psittacula krameri ([#74](https://github.com/arnegiacomo/fugleramme/pull/74),
  [`7ea7dde`](https://github.com/arnegiacomo/fugleramme/commit/7ea7dde098d2c9a6e3b939c2d6de5d25819f94c4))

- **assets**: Add Psittacula krameri #44 ([#74](https://github.com/arnegiacomo/fugleramme/pull/74),
  [`7ea7dde`](https://github.com/arnegiacomo/fugleramme/commit/7ea7dde098d2c9a6e3b939c2d6de5d25819f94c4))

### Chores

- #65 file shipped plates under the species' current name
  ([#73](https://github.com/arnegiacomo/fugleramme/pull/73),
  [`c056d7c`](https://github.com/arnegiacomo/fugleramme/commit/c056d7cdf5d3ad644cf09642d650453f4756e856))


## v0.20.1 (2026-09-11)

### Bug Fixes

- **assets**: Add Myiopsitta monachus ([#70](https://github.com/arnegiacomo/fugleramme/pull/70),
  [`a492ea4`](https://github.com/arnegiacomo/fugleramme/commit/a492ea4ff84db9ada00fefbf70992c5a7711f049))


## v0.20.0 (2026-09-11)

### Chores

- **logs**: Name dropped species in common and scientific
  ([`7d1775f`](https://github.com/arnegiacomo/fugleramme/commit/7d1775f0b3803495cb413602a5362af5c4ce4e20))

### Features

- #64 add a panel refresh floor and sub-hour lookback windows
  ([`8220ec7`](https://github.com/arnegiacomo/fugleramme/commit/8220ec7b8b65f1fffa8ae3a8e20d2b0273e7a7ba))


## v0.19.3 (2026-09-11)

### Bug Fixes

- #65 take a reclassified bird's plates from both names
  ([#71](https://github.com/arnegiacomo/fugleramme/pull/71),
  [`b164a84`](https://github.com/arnegiacomo/fugleramme/commit/b164a8421f1d2b49df9bb5930fe0d9486ea7d843))


## v0.19.2 (2026-09-11)

### Bug Fixes

- **assets**: Add Estrilda astrild ([#72](https://github.com/arnegiacomo/fugleramme/pull/72),
  [`02f6922`](https://github.com/arnegiacomo/fugleramme/commit/02f6922fc71e8d60791e70ce5368fe69d2699395))


## v0.19.1 (2026-09-10)

### Bug Fixes

- **admin**: Open the hint bubble on tap
  ([`a0463b6`](https://github.com/arnegiacomo/fugleramme/commit/a0463b6c8d553ce0af4bb75ed1c296bec236a3cc))


## v0.19.0 (2026-09-10)

### Documentation

- Simplify the missing-artwork note
  ([`30bf104`](https://github.com/arnegiacomo/fugleramme/commit/30bf1041d1e9819067ac30dbe6e0313555c4855e))

### Features

- Draw only birds, ignoring the detector's other taxa
  ([`93791f3`](https://github.com/arnegiacomo/fugleramme/commit/93791f32d45f5c64f451f9b8752a46f105821f0a))


## v0.18.2 (2026-09-10)

### Bug Fixes

- Log the species a style cannot draw
  ([`82e3d3a`](https://github.com/arnegiacomo/fugleramme/commit/82e3d3a2ae2fe9468b8aa13c4d759b11cec00238))


## v0.18.1 (2026-09-10)

### Bug Fixes

- #65 fold a reclassified species' two names into one bird
  ([`1993eb6`](https://github.com/arnegiacomo/fugleramme/commit/1993eb6c62bf725935713488a61b6a543a5d480c))

- **assets**: Add Branta Canadensis
  ([`c5b201f`](https://github.com/arnegiacomo/fugleramme/commit/c5b201fe7bff74a017d81e37654b39c9f7ac2a47))

### Documentation

- Fill in the v0.18.0 changelog entry
  ([`532b24d`](https://github.com/arnegiacomo/fugleramme/commit/532b24da1dfaabb2e96ba83dcd04d229ed64ca72))


## v0.18.0 (2026-09-09)

### Features

- **admin**: Drop the render cap and default to a limit of 40
  ([#53](https://github.com/arnegiacomo/fugleramme/issues/53),
  [`0b2a2d9`](https://github.com/arnegiacomo/fugleramme/commit/0b2a2d92991ed4bcb5fb6ac93d66fc0d9c524d93))

- **admin**: Offer 1 and 3 hour lookback windows
  ([#59](https://github.com/arnegiacomo/fugleramme/issues/59),
  [`0c09156`](https://github.com/arnegiacomo/fugleramme/commit/0c09156722eda56b2983beb7403c8a51d884905b))

- **admin**: Rank the rarest by the whole record too
  ([#53](https://github.com/arnegiacomo/fugleramme/issues/53),
  [`47c3679`](https://github.com/arnegiacomo/fugleramme/commit/47c367912bc1033bd3d3e34cbc60fcb54cd4ba1e))

- **admin**: Replace field parentheticals with info badges
  ([`fa97881`](https://github.com/arnegiacomo/fugleramme/commit/fa978819e97f1f8022d4d4942f36e30fe8c18e69))

- Limit and rank the collage
  ([#57](https://github.com/arnegiacomo/fugleramme/pull/57),
  [#53](https://github.com/arnegiacomo/fugleramme/issues/53),
  [`f5dfc51`](https://github.com/arnegiacomo/fugleramme/commit/f5dfc51b5ae5dc81f9a4ba89674a60541c96c31c))

### Refactoring

- Tidy the selection helpers and trim comments
  ([#53](https://github.com/arnegiacomo/fugleramme/issues/53),
  [`77b061a`](https://github.com/arnegiacomo/fugleramme/commit/77b061a094e8349e169b92035badbfed796454f8))


## v0.17.1 (2026-09-09)

### Bug Fixes

- **assets**: Add Apus pallidus ([#55](https://github.com/arnegiacomo/fugleramme/pull/55),
  [`43b461a`](https://github.com/arnegiacomo/fugleramme/commit/43b461a4d7cd8f5ac8aa31986c56dafc576ae91e))


## v0.17.0 (2026-09-08)

### Features

- **admin**: Link a plate's name to its source
  ([`5222073`](https://github.com/arnegiacomo/fugleramme/commit/52220735b17c564edb08ce3cf2fdf4e60b0b4b17))


## v0.16.7 (2026-09-07)

### Bug Fixes

- **assets**: Add panurus-biarmicus
  ([`63958a4`](https://github.com/arnegiacomo/fugleramme/commit/63958a441003af96d6b7ee31a89021eddad36d5f))

- **assets**: Add phylloscopus-inornatus
  ([`e4cdd4f`](https://github.com/arnegiacomo/fugleramme/commit/e4cdd4fb539460a4976f6c9dbf4bd84cb25b2858))


## v0.16.6 (2026-09-07)

### Bug Fixes

- **assets**: Add Sturnus unicolor ([#49](https://github.com/arnegiacomo/fugleramme/pull/49),
  [`17e6805`](https://github.com/arnegiacomo/fugleramme/commit/17e680518a3f48055ecce6649e1a3bd7baae5891))

- **assets**: Match sturnus-unicolor colour to the shipped set
  ([#49](https://github.com/arnegiacomo/fugleramme/pull/49),
  [`17e6805`](https://github.com/arnegiacomo/fugleramme/commit/17e680518a3f48055ecce6649e1a3bd7baae5891))

### Documentation

- Make PRs the door for artwork contributions
  ([`5ceea7d`](https://github.com/arnegiacomo/fugleramme/commit/5ceea7d49a31144f55c6bd3f3b4b18df0f56b96b))

### Testing

- Require every manifest source to name its key in ATTRIBUTION.md
  ([`8fb25a2`](https://github.com/arnegiacomo/fugleramme/commit/8fb25a2ab6df540d059c5ecd0afe53ea29760ce2))


## v0.16.5 (2026-09-06)

### Bug Fixes

- Add erithacus-rubecula-2
  ([`2e47948`](https://github.com/arnegiacomo/fugleramme/commit/2e479486fdde15ea1a543fb56bd799babb7030fc))


## v0.16.4 (2026-09-06)

### Bug Fixes

- Rallus-aquaticus-3 -> porzana-porzana-2
  ([`ca18880`](https://github.com/arnegiacomo/fugleramme/commit/ca188808e9338e7a496feb0d6644d7b04c0669f5))

- **assets**: Add passer hispaniolensis
  ([`c14baae`](https://github.com/arnegiacomo/fugleramme/commit/c14baae1bdb76c871acb3bce10aac03884f2df7d))


## v0.16.3 (2026-09-06)

### Bug Fixes

- **assets**: Add Streptopelia decaocto
  ([`37ab757`](https://github.com/arnegiacomo/fugleramme/commit/37ab7577fbe2e6821e8c94a202866d1b2df4d37c))

### Chores

- #44 add artwork import tool
  ([`d1f99f3`](https://github.com/arnegiacomo/fugleramme/commit/d1f99f30eb0c7761cb3de324cbf072d70cdd0f3f))

- Create FUNDING.yml
  ([`c525352`](https://github.com/arnegiacomo/fugleramme/commit/c5253526362696f5b9c5f9ea797c6be51ad46539))

### Documentation

- Typos
  ([`e11ed9a`](https://github.com/arnegiacomo/fugleramme/commit/e11ed9abf152549cd33ac2022729cc60f3f893cb))


## v0.16.2 (2026-09-06)

### Bug Fixes

- #45 say when the detector will not serve its locale list
  ([`3fdbb71`](https://github.com/arnegiacomo/fugleramme/commit/3fdbb711c22e350dd301e3ec09eba65b3f3d98e3))

### Chores

- Add license to pyproject.toml
  ([`18a3485`](https://github.com/arnegiacomo/fugleramme/commit/18a3485b88c7bbbf22ef411aa010a86a347a10cd))

### Documentation

- #40 fix HDMI kiosk instructions for Raspberry Pi OS Lite
  ([`9cf25c1`](https://github.com/arnegiacomo/fugleramme/commit/9cf25c1c34019baff75f545367d57fdcd58d7152))

- Put the early-development note in a callout
  ([`f47af25`](https://github.com/arnegiacomo/fugleramme/commit/f47af25311b3191c82606e20772a6ec72db81ae9))


## v0.16.1 (2026-09-05)

### Bug Fixes

- #43 render the admin before detector/data exists
  ([`7d8f372`](https://github.com/arnegiacomo/fugleramme/commit/7d8f372e367e49a723d550d7dba2d6b6cdc5868d))


## v0.16.0 (2026-09-05)

### Bug Fixes

- #29 clear a setting from an emptied admin field
  ([`648083c`](https://github.com/arnegiacomo/fugleramme/commit/648083c80fa3287cb0bb16095cb6c6488ca2bd11))

- #29 default the reboot prompt to yes
  ([`77efa79`](https://github.com/arnegiacomo/fugleramme/commit/77efa79b51c6051ab1147137aa3addb90a349fec))

- #29 drop the held kiosk page when the detector changes
  ([`ab0481b`](https://github.com/arnegiacomo/fugleramme/commit/ab0481b510a8e2d860dc6ec78c16b129faea0c16))

- #29 report authentication in the check and derive the bundled URL
  ([`a6eaf01`](https://github.com/arnegiacomo/fugleramme/commit/a6eaf01d5d8b1f9e051a365697c42eb7f38b244d))

- #29 take the next free port when nobody can be asked
  ([`a2f321f`](https://github.com/arnegiacomo/fugleramme/commit/a2f321f4f9c5c3d3920592fccba3560d5f6a9ace))

- #29 tell the kiosk to wait rather than show a broken image
  ([`ba02b4c`](https://github.com/arnegiacomo/fugleramme/commit/ba02b4c81a3db23661d78c584376e7a4630bbe14))

- Phylloscopus-collybita-4 -> phylloscopus-collybita
  ([`2a63676`](https://github.com/arnegiacomo/fugleramme/commit/2a63676057ce1649ae395b0ec5b6cf968f47c95f))

### Documentation

- #29 a detector anywhere on the network
  ([`20a5a4f`](https://github.com/arnegiacomo/fugleramme/commit/20a5a4fbc3321d785ee467f71b0284af353ac71a))

- #29 correct the install prompts and the kiosk's outage behaviour
  ([`e30ef6d`](https://github.com/arnegiacomo/fugleramme/commit/e30ef6ded0b6450e9a9bf073d990332f42ebe10b))

- #29 document changing the ports, drop the detector README
  ([`f805ba0`](https://github.com/arnegiacomo/fugleramme/commit/f805ba003b6970e34c39830feee7a30c18a07978))

- #29 simplify the install and detector pages
  ([`33845fe`](https://github.com/arnegiacomo/fugleramme/commit/33845feb25a22fd1bf5469ad6762a7f589f011c1))

- Troubleshooting curl cert error
  ([`27c31bf`](https://github.com/arnegiacomo/fugleramme/commit/27c31bfe4de3e76cb93de09617b760efbdb42c1b))

### Features

- #29 choose the detector and ports at install
  ([`7ebb99d`](https://github.com/arnegiacomo/fugleramme/commit/7ebb99d34193c493572b2b92883e6d142411e98a))

- #29 offer to stop the bundled detector when pointing elsewhere
  ([`d018bd8`](https://github.com/arnegiacomo/fugleramme/commit/d018bd8d907d1fc75f2cf04ddaf7e9c65c715d34))

- #29 read detections from BirdNET-Go's API
  ([`2c6fb4c`](https://github.com/arnegiacomo/fugleramme/commit/2c6fb4c5a20c75d66fb4f9ed85ec069363a5791a))

- #29 tighten the admin's detector and save controls
  ([`9a21b5b`](https://github.com/arnegiacomo/fugleramme/commit/9a21b5bb38d69282a13edcb8a8c84b6dc620b4ee))


## v0.15.3 (2026-09-04)

### Bug Fixes

- Erithacus-rubecula gould -> dresser
  ([`c04bcea`](https://github.com/arnegiacomo/fugleramme/commit/c04bceae29d2c407bb6c5ca1a22a87d54ca7e63f))

### Chores

- Simplify mic-check logic and docs
  ([`917154d`](https://github.com/arnegiacomo/fugleramme/commit/917154daf5b7be6c0d438e0e002bf065d9cfeac9))

### Documentation

- Editing artwork with Krita
  ([`f77843c`](https://github.com/arnegiacomo/fugleramme/commit/f77843c1901857d17d5566f4d27114190953b95e))

- Install retry
  ([`bc7d885`](https://github.com/arnegiacomo/fugleramme/commit/bc7d8855e2be86e9d9528cde061de0b079dccd09))


## v0.15.2 (2026-09-03)

### Bug Fixes

- Install script from repo-root
  ([`8f4bae0`](https://github.com/arnegiacomo/fugleramme/commit/8f4bae0655bfea81ff1d2ddddf06de2761d2be08))

### Chores

- Add issue templates
  ([`c79c356`](https://github.com/arnegiacomo/fugleramme/commit/c79c3560ee924bcc08baea65ce2d5ef1aa9805d5))

### Documentation

- Photograph the frame and re-render the art previews
  ([`b0d39a6`](https://github.com/arnegiacomo/fugleramme/commit/b0d39a65e6c9a215c58824f4bf4615ad70398b90))


## v0.15.1 (2026-08-30)

### Performance Improvements

- Reject pack collisions on a probe row before the full footprint
  ([`aac77d3`](https://github.com/arnegiacomo/fugleramme/commit/aac77d30533f37e4f6be29cd56102c46c9d1e739))


## v0.15.0 (2026-08-30)

### Bug Fixes

- #3 bump BirdNET-Go to 20260823
  ([`011d720`](https://github.com/arnegiacomo/fugleramme/commit/011d72072f5ad41c82475164daf5d2ae2456e009))

### Chores

- Link to fugleramme.arnegiacomo.dev
  ([`4b2452b`](https://github.com/arnegiacomo/fugleramme/commit/4b2452bd1114cc61da535d2be8fce7d124252234))

### Features

- #2 show the detector version in the admin
  ([`ac364ef`](https://github.com/arnegiacomo/fugleramme/commit/ac364ef39e6dd8560654621e982f3f7839783170))

- #3 converge the detector on self-update
  ([`2ee1dbc`](https://github.com/arnegiacomo/fugleramme/commit/2ee1dbc98a9561081a47354df42260e6b931ec5a))


## v0.14.1 (2026-08-22)

### Bug Fixes

- #21 extract regulus-reguluses from troglodytes-troglodytes-2.png
  ([`c17702f`](https://github.com/arnegiacomo/fugleramme/commit/c17702fabcd2747739889ea1230968b8a3a49122))

### Chores

- CLAUDE.md -> AGENTS.md
  ([`ff13772`](https://github.com/arnegiacomo/fugleramme/commit/ff137720554578fbd16a965224f97097920aea00))

- Update CLAUDE.md
  ([`a612964`](https://github.com/arnegiacomo/fugleramme/commit/a612964c6754e310048267d0dc10b9741b117076))


## v0.14.0 (2026-08-22)

### Chores

- Ignore rawpixel-scrape
  ([`bdea9fe`](https://github.com/arnegiacomo/fugleramme/commit/bdea9febc74071806f913aca124fa2a6cee4233e))

### Features

- #21 add 68 von Wright plates from rawpixel
  ([`28b4728`](https://github.com/arnegiacomo/fugleramme/commit/28b47289fc0437783ed2e00c2bbb2a6d762f94c4))

### Refactoring

- Give a style birds/ and perches/ under assets/artwork
  ([`6a21f89`](https://github.com/arnegiacomo/fugleramme/commit/6a21f89a6868f55b7c5e4055d718ec491d98b804))

- Record artwork provenance in a style manifest
  ([`738c3cd`](https://github.com/arnegiacomo/fugleramme/commit/738c3cddaa94952696f6d3a7a81708c5ac053835))


## v0.13.0 (2026-08-16)

### Bug Fixes

- #1 pack the collage once and scale it to the output
  ([`819dd8c`](https://github.com/arnegiacomo/fugleramme/commit/819dd8cc1fbc48d657573200175f2404b0582643))

- #1 pack the kiosk and the panel into the same shape
  ([`f539f4f`](https://github.com/arnegiacomo/fugleramme/commit/f539f4fd1a5cdd3a38942062eacf2c13dcb5230b))

### Chores

- Apply ruff format
  ([`dc4cd59`](https://github.com/arnegiacomo/fugleramme/commit/dc4cd59188e9164f7011d124f42706b944f68639))

- Claude doctor
  ([`3d967db`](https://github.com/arnegiacomo/fugleramme/commit/3d967db364770aad570a4c4426527809f7156bf7))

- Ignore the format commit in git blame
  ([`e6465cb`](https://github.com/arnegiacomo/fugleramme/commit/e6465cb098bc248043ffc03bf8fd0f0116f25303))

### Continuous Integration

- Run tests, ruff, mypy and shellcheck on push and PRs
  ([`d9e00fd`](https://github.com/arnegiacomo/fugleramme/commit/d9e00fd47fc02d782f3898b9f1d47c57d7e359d9))

### Documentation

- Add contributing guide
  ([`e26830a`](https://github.com/arnegiacomo/fugleramme/commit/e26830a068a4c3ebd40ccbf93f8177c3b99cca9d))

### Features

- #1 write the plate dates in the reader's language
  ([`70ea7cd`](https://github.com/arnegiacomo/fugleramme/commit/70ea7cdf61dc1102366f5fdf9af71f526524959a))

### Performance Improvements

- #1 share one pack between the panel and the kiosk
  ([`96eaaab`](https://github.com/arnegiacomo/fugleramme/commit/96eaaab41f0ada1bca21e916884885848751a934))

### Refactoring

- Satisfy ruff and mypy
  ([`8d492c6`](https://github.com/arnegiacomo/fugleramme/commit/8d492c6c369395ed4828aab7f44cf478eddaac33))


## v0.12.5 (2026-08-15)

### Bug Fixes

- #1 hold the collage when a bird already on it calls again
  ([`2c76e31`](https://github.com/arnegiacomo/fugleramme/commit/2c76e3115da9684191b455bb234c91a206f081af))

- Increase margin 0.03 -> 0.04
  ([`eb1ea66`](https://github.com/arnegiacomo/fugleramme/commit/eb1ea666dbea6a7b3775f4298355a3afe1079cf5))

### Chores

- Use the datetime.UTC alias throughout
  ([`91b523f`](https://github.com/arnegiacomo/fugleramme/commit/91b523f71a05b1fbf1b0ac0a218d640e149a20d5))

### Documentation

- #2 note the web page split in CLAUDE.md
  ([`cefb1c5`](https://github.com/arnegiacomo/fugleramme/commit/cefb1c5dd8bc4ff8f76ebe00d02b6599b8396962))

- Repoint changelog links after the history rewrite
  ([`474816f`](https://github.com/arnegiacomo/fugleramme/commit/474816fc3f1a6c5201d65c9ef904163e352518ac))

### Refactoring

- #1 split the render and web modules into packages
  ([`c3a4eae`](https://github.com/arnegiacomo/fugleramme/commit/c3a4eaedbdddba8ff8b07f16afc0afdc1d045fcf))

- #2 split the admin page out of the http server
  ([`292b757`](https://github.com/arnegiacomo/fugleramme/commit/292b7578e96e8bb9b2c87d2c436350d84076347d))

### Testing

- #2 cover the admin page and the server's routes
  ([`ee4a54c`](https://github.com/arnegiacomo/fugleramme/commit/ee4a54ce5ebeb1d7aee725fdde79db6f92c3904b))


## v0.12.4 (2026-08-13)

### Bug Fixes

- Prune stale tags through _run, not subprocess
  ([`9886722`](https://github.com/arnegiacomo/fugleramme/commit/98867225c996005b06830e8859f56e833ed04578))

- Shallow-clone the repo on the Pi
  ([`4bb9e52`](https://github.com/arnegiacomo/fugleramme/commit/4bb9e5246adda06f37d52fe97a4ae2fc7f31c088))

### Chores

- #24 add loc docs, fix broken link
  ([`d8f4eeb`](https://github.com/arnegiacomo/fugleramme/commit/d8f4eeba72a352126373600a1cac69e5fa572e6e))

- Add "get in touch" - plz buy comment
  ([`890f431`](https://github.com/arnegiacomo/fugleramme/commit/890f43120bace4a64f665036ef499379250924f2))

- Restore bird plates after history rewrite
  ([`59760f7`](https://github.com/arnegiacomo/fugleramme/commit/59760f7e7394d8210ec96600841aaa384b2c75f9))

### Documentation

- #24 add notes on birdnet config
  ([`94fe609`](https://github.com/arnegiacomo/fugleramme/commit/94fe609c687a61c13ccb4789edf9b62e3dd9fce8))

- Fix broken paths
  ([`40716c9`](https://github.com/arnegiacomo/fugleramme/commit/40716c904d5a1cecf2e52297e3ebe78430b83d8d))

- Note BirdNET-Go licensing
  ([`36b82f5`](https://github.com/arnegiacomo/fugleramme/commit/36b82f57e457e59f5ae9ab7e8329811c989f773b))

### Performance Improvements

- Crop and resample bird plates to 1200px
  ([`376318c`](https://github.com/arnegiacomo/fugleramme/commit/376318c388aa2f357a7f82adcfeea2a5dd09e61a))


## v0.12.3 (2026-08-11)

### Bug Fixes

- #25 add margin to account for passepartout
  ([`7628249`](https://github.com/arnegiacomo/fugleramme/commit/7628249059b34958a5f1fd517dadf3e04f534edd))

### Documentation

- #24 update hardware docs
  ([`e496b5b`](https://github.com/arnegiacomo/fugleramme/commit/e496b5bc740e3997535bb2b34b9003e8f58f98a3))


## v0.12.2 (2026-08-10)

### Bug Fixes

- #2 spinner for the check, bar for the install
  ([`dc5a38d`](https://github.com/arnegiacomo/fugleramme/commit/dc5a38db4f0e2cc00763553c2e2bf0e95e497337))


## v0.12.1 (2026-08-10)

### Bug Fixes

- #2 line up the update row, and say when a new version landed
  ([`ec93109`](https://github.com/arnegiacomo/fugleramme/commit/ec931097b631839605faf6f04d448deb8db0eab4))


## v0.12.0 (2026-08-10)

### Features

- #2 show update progress, and let a slow download finish
  ([`0a392e0`](https://github.com/arnegiacomo/fugleramme/commit/0a392e094eebff61050343a88dc65d598be43433))


## v0.11.0 (2026-08-09)

### Documentation

- #17 say what the bird cap is actually for
  ([`c5dc21c`](https://github.com/arnegiacomo/fugleramme/commit/c5dc21c72708cf8c40481042f6b9f4ee8351dcbb))

- #17 update documentation
  ([`cd77518`](https://github.com/arnegiacomo/fugleramme/commit/cd77518473714549aa676d889f9d01cf34700ff8))

### Features

- #17 all-time lookback, so the collage keeps growing
  ([`9ec57db`](https://github.com/arnegiacomo/fugleramme/commit/9ec57db6695bbfdf366fef3798e85027fc40b496))

- #17 Cormorant Garamond for the plate pages
  ([`0c436cb`](https://github.com/arnegiacomo/fugleramme/commit/0c436cbcad541de48a72862894d909d910e9ac94))

- #17 display modes, walked by button A
  ([`ad390d7`](https://github.com/arnegiacomo/fugleramme/commit/ad390d71ea247b4deb40871424210b5007ce4b99))

- #17 rotate the bird of the day's plate each lap
  ([`9dbff9c`](https://github.com/arnegiacomo/fugleramme/commit/9dbff9c214c0c72b274316c97c46fbc482ba8193))


## v0.10.0 (2026-08-08)

### Chores

- "humanize" docs
  ([`3fd728e`](https://github.com/arnegiacomo/fugleramme/commit/3fd728e2e454de83a4bdd03300a1c5e3181bc5d3))

### Documentation

- Condense CLAUDE.md, bullets over prose
  ([`e1860fe`](https://github.com/arnegiacomo/fugleramme/commit/e1860fe1689109f4dc188636ff6cd32e6957bc56))

- Render GitHub callouts as admonitions
  ([`2596544`](https://github.com/arnegiacomo/fugleramme/commit/2596544782ec5077db0849a9ccbe71c9c0657dbb))

### Features

- Curl-able install.sh, setup.sh becomes run.sh
  ([`11e4107`](https://github.com/arnegiacomo/fugleramme/commit/11e4107bbd85dc82dda5f97b30a0456fd70d06ec))


## v0.9.0 (2026-08-03)

### Bug Fixes

- #13 hold one perch per day, shared by panel and kiosk
  ([`6504552`](https://github.com/arnegiacomo/fugleramme/commit/6504552899a2ba1100259bbdce5d2de642758299))

### Chores

- #13 untrack the workstation-only artwork pipeline
  ([`8b90eb2`](https://github.com/arnegiacomo/fugleramme/commit/8b90eb29d6de93db7fa6aeaa5b3b180d01d9da26))

### Features

- #13 curate one artwork style, held per species while a bird is in the window
  ([`7568b80`](https://github.com/arnegiacomo/fugleramme/commit/7568b80e8f4488b495dce1c06046a5b4e7bd5019))


## v0.8.0 (2026-08-02)

### Features

- #16 bind the panel buttons to presentation settings
  ([`2a2207c`](https://github.com/arnegiacomo/fugleramme/commit/2a2207ce3d4323e5e11d04fd936ee1a1dfefc4a8))


## v0.7.0 (2026-08-02)

### Features

- #5 species names in the reader's language, from BirdNET-Go
  ([`47cb3d2`](https://github.com/arnegiacomo/fugleramme/commit/47cb3d2740417f88f5f6c254125ba54ccb8a42b4))


## v0.6.0 (2026-08-02)

### Features

- #2 preview unsaved settings and guard against losing them
  ([`e957d8b`](https://github.com/arnegiacomo/fugleramme/commit/e957d8bdd1c494792b89fbaffd7174d5cf1efa58))


## v0.5.0 (2026-08-02)

### Bug Fixes

- #2 force the update checkout so a re-locked uv.lock cannot block it
  ([`e0b6949`](https://github.com/arnegiacomo/fugleramme/commit/e0b6949ab94168ee3cb69b7e74c2c64420bae7a6))

### Chores

- Re-lock uv.lock in the release commit
  ([`0b38b4e`](https://github.com/arnegiacomo/fugleramme/commit/0b38b4e5638796f05d4f8f1a7215f2aab0f108ea))

### Features

- #2 show install progress and reload the admin page when the update lands
  ([`e0caba8`](https://github.com/arnegiacomo/fugleramme/commit/e0caba8e493e7ca29713f592c71e834a821dc40c))


## v0.4.0 (2026-08-02)

### Chores

- Sync uv.lock to v0.3.0
  ([`7a2f87d`](https://github.com/arnegiacomo/fugleramme/commit/7a2f87ddb5fd686c780d2611839c10c6eb1fddd4))

### Documentation

- Reword the hardware parts table header
  ([`03d5ea1`](https://github.com/arnegiacomo/fugleramme/commit/03d5ea1c9f342ccdfb5237c18f30b473248ec0c5))

### Features

- #5 render species names on the collage
  ([`48e597e`](https://github.com/arnegiacomo/fugleramme/commit/48e597e1439fe3787359504a159c591ef6cb7054))


## v0.3.0 (2026-08-02)

### Features

- #15 pin analysis defaults in the detector config template
  ([`eac6c42`](https://github.com/arnegiacomo/fugleramme/commit/eac6c42e1cc5818f0b217076090e0013f85e3742))


## v0.2.0 (2026-08-02)

### Features

- #2 check for and install tagged releases from the admin page
  ([`9b08ea0`](https://github.com/arnegiacomo/fugleramme/commit/9b08ea093caa373cbc600b91e5753781d86ac94a))


## v0.1.1 (2026-08-02)

### Bug Fixes

- #2 probe the internet on first load and show the mDNS hostname
  ([`6cc088a`](https://github.com/arnegiacomo/fugleramme/commit/6cc088a63ac52a8ebe7a01fd85b1e708b6b67fed))


## v0.1.0 (2026-08-02)

- Initial Release
