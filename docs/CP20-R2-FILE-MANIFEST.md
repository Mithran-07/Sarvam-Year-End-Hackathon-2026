# CP20-R2 — Public Release Candidate File Manifest

**Status:** **`RELEASE_CANDIDATE_READY`** *(zero commits, zero pushes, zero staged files)*  
**Total Public Candidate Files (`git ls-files --cached --others --exclude-standard`):** **`143`**  
**Tracked (`HEAD`):** `19` (`7` modified, `12` unchanged) · **Untracked-Included:** `124` · **Staged:** `0` · **Gitignored Private / Dataset Artifacts Excluded:** `90` (`33` private docs/runtime/credentials/archives + `57` raw dataset files under `data/`)

---

## 1. Summary by Top-Level Directory

| Directory | Candidate Files |
| :--- | ---: |
| `(root)` | `7` |
| `.streamlit/` | `1` |
| `docs/` | `48` |
| `results/` | `6` |
| `specs/` | `3` |
| `src/` | `49` |
| `tests/` | `29` |
| **Total** | **`143`** |

---

## 2. Category (a) — Tracked Modified Files (`7`)

- `.gitignore`
- `README.md`
- `docs/PRISM_API_EVIDENCE.md`
- `pyproject.toml`
- `requirements.txt`
- `src/conformaindic/prism_client.py`
- `src/pilot.py`

### Tracked Unchanged Files (`12`)

- `.env.example`
- `specs/CODING-AGENT-HANDOVER-pilot.md`
- `specs/FINAL-execution-specification.md`
- `specs/SPEC-AMENDMENT-statistical-and-deployment.md`
- `src/conformaindic/__init__.py`
- `src/conformaindic/baseline.py`
- `src/conformaindic/demo.py`
- `src/conformaindic/scenarios.py`
- `src/conformaindic/validation.py`
- `tests/test_baseline_and_demo.py`
- `tests/test_pilot_checks.py`
- `tests/test_validation.py`

---

## 3. Category (b) — Untracked-Included Candidate Files (`124`)

- `.streamlit/config.toml`
- `THIRD_PARTY_NOTICES.md`
- `docs/CANDIDATE-P0-PLAN-REVIEW.md`
- `docs/CHECKPOINT_STATUS.md`
- `docs/CONFORMAINDIC-LANGUAGE-CAPABILITY-MATRIX.md`
- `docs/CONFORMAINDIC-PRODUCT-IMPLEMENTATION.md`
- `docs/CONFORMAINDIC-PRODUCT-INTERFACE-HANDOVER.md`
- `docs/CONFORMAINDIC-SCIENCE-IMPLEMENTATION.md`
- `docs/CONFORMAINDIC-SCIENCE-INTERFACE-HANDOVER.md`
- `docs/CONFORMAINDIC-SCIENTIFIC-PREREGISTRATION.md`
- `docs/CP12_VERIFICATION_REPORT.md`
- `docs/CP15-INTEGRATION-REPORT.md`
- `docs/CP16-INTEGRATED-VERIFICATION.md`
- `docs/CP17-R-FIXTURE-PROVENANCE.md`
- `docs/CP17-R-INDEPENDENT-VERIFICATION.md`
- `docs/CP17-VR-OWNER-DECISION-REGISTER.md`
- `docs/CP17-VR-PROTOCOL-DEVIATION-REGISTER.md`
- `docs/CP17-VR-REMEDIATION-REPORT.md`
- `docs/CP17-VR-RESERVE-TEST-PROPOSAL.md`
- `docs/CP18-ACCESSIBILITY-REPORT.md`
- `docs/CP18-DEMO-RUNBOOK.md`
- `docs/CP18-DESIGN-SYSTEM.md`
- `docs/CP18-FIGMA-DESIGN-MAPPING.md`
- `docs/CP18-IMPLEMENTATION-REPORT.md`
- `docs/CP18-INDEPENDENT-VERIFICATION.md`
- `docs/CP20-HACKATHON-SUBMISSION-PACK.md`
- `docs/CP20-LIVE-VERIFICATION-PLAYBOOK.md`
- `docs/CP20-PUBLIC-RELEASE-REVIEW.md`
- `docs/CP20-R-PUBLIC-RELEASE-AUDIT.md`
- `docs/CP20-R2-FILE-MANIFEST.md`
- `docs/CP20-R2-VERIFICATION-REPORT.md`
- `docs/CP9_LEAKAGE_RECOUNT_AND_MULTIPLICITY.md`
- `docs/DATASET_LEAKAGE_RESOLUTION_PROPOSAL.md`
- `docs/DAY2_EXECUTION_PLAN.md`
- `docs/DECISION_REGISTER.md`
- `docs/FINDING_REMEDIATION_MATRIX.md`
- `docs/INDEPENDENT_MATH_TEST_REPORT.md`
- `docs/MASSIVE_DATASET_AUDIT.md`
- `docs/PILOT_HARDENING_PROPOSAL.md`
- `docs/PROJECT_QUALITY_AUDIT.md`
- `docs/PROPOSAL_SEVEN_PRODUCT_INTEGRATIONS.md`
- `docs/PROPOSAL_TEN_LANGUAGE_EXPANSION.md`
- `docs/RESEARCH_PROVENANCE.md`
- `docs/SARVAM_PRODUCT_INTEGRATIONS.md`
- `docs/screenshots/desktop_1440_analyze.png`
- `docs/screenshots/desktop_1440_evidence_policy.png`
- `docs/screenshots/desktop_1440_language_lab.png`
- `docs/screenshots/desktop_1440_product_readiness.png`
- `docs/screenshots/mobile_390_analyze.png`
- `results/candidate_frozen_p0_plan.json`
- `results/fixtures/fixture_provenance.json`
- `results/fixtures/synthetic_doc_en_1page.pdf`
- `results/massive_1_1_audit.json`
- `results/massive_1_1_option3_manifest.json`
- `results/pilot_train_manifest.json`
- `src/conformaindic/app.py`
- `src/conformaindic/app_service.py`
- `src/conformaindic/data/__init__.py`
- `src/conformaindic/data/app_examples.py`
- `src/conformaindic/data/cached_pilot_view.py`
- `src/conformaindic/data/languages.py`
- `src/conformaindic/data/massive.py`
- `src/conformaindic/data/taxonomy.py`
- `src/conformaindic/execution_lock.py`
- `src/conformaindic/exploratory_ledger.py`
- `src/conformaindic/governance/__init__.py`
- `src/conformaindic/governance/contracts.py`
- `src/conformaindic/governance/decision.py`
- `src/conformaindic/governance/integrity.py`
- `src/conformaindic/integrations/__init__.py`
- `src/conformaindic/integrations/bulbul.py`
- `src/conformaindic/integrations/common.py`
- `src/conformaindic/integrations/dictate.py`
- `src/conformaindic/integrations/doc_ai.py`
- `src/conformaindic/integrations/fixtures.py`
- `src/conformaindic/integrations/prism.py`
- `src/conformaindic/integrations/registry.py`
- `src/conformaindic/integrations/saaras.py`
- `src/conformaindic/integrations/sarvam_105b.py`
- `src/conformaindic/integrations/token_factory.py`
- `src/conformaindic/integrations/translate.py`
- `src/conformaindic/science/__init__.py`
- `src/conformaindic/science/baselines.py`
- `src/conformaindic/science/calibration.py`
- `src/conformaindic/science/conformal.py`
- `src/conformaindic/science/metrics.py`
- `src/conformaindic/science/p0_evidence.py`
- `src/conformaindic/science/p0_protocol.py`
- `src/conformaindic/science/probability.py`
- `src/conformaindic/science/selective_risk.py`
- `src/conformaindic/science/synthetic.py`
- `src/conformaindic/ui/__init__.py`
- `src/conformaindic/ui/components.py`
- `src/conformaindic/ui/observatory_views.py`
- `src/conformaindic/ui/theme.py`
- `src/conformaindic/ui/workbench_views.py`
- `src/exploratory_smoke.py`
- `streamlit_app.py`
- `tests/p0_fixtures.py`
- `tests/test_a1_acceptance.py`
- `tests/test_app_and_service.py`
- `tests/test_cp10_adapter_security_adversarial.py`
- `tests/test_cp15_integration.py`
- `tests/test_cp17r_endpoint_and_docai.py`
- `tests/test_cp17r_exploratory_runner.py`
- `tests/test_cp17r_probe_and_ledger.py`
- `tests/test_cp17vr_cached_pilot_view.py`
- `tests/test_cp17vr_evidence_integrity.py`
- `tests/test_cp18_command_center.py`
- `tests/test_cp20r_public_release.py`
- `tests/test_cp8_governance_adversarial.py`
- `tests/test_cp8_statistical_adversarial.py`
- `tests/test_cp9_leakage_and_hygiene_readonly.py`
- `tests/test_dataset_and_multilingual.py`
- `tests/test_governance_a1_a2.py`
- `tests/test_integrations_7products.py`
- `tests/test_p0_protocol_and_receipts.py`
- `tests/test_p0_science.py`
- `tests/test_p1_dataset_leakage.py`
- `tests/test_p2_pilot_hardening.py`
- `tests/test_p3_dictate_and_workflows.py`
- `tests/test_p4_p5_multilingual_app.py`
- `tests/test_research5_math_acceptance.py`
- `tests/test_science_engine.py`

---

## 4. Category (c) — Staged Files (`0`)

- *(None — `git diff --cached --name-only` is empty; `0` files staged.)*

---

## 5. Category (d) — Gitignored-Excluded Private Artifacts (`90` Files · Names Only, Zero Private Content)

### Credentials, Archives, Excluded Historical Docs & Private Runtime Files (`33`)

- `.env`
- `ConformaIndic-Day2-Independent-Audit.zip`
- `docs/API_AUTHORIZATION_PROPOSAL.md`
- `docs/CONFORMAINDIC-LIVE-VERIFICATION-PROPOSAL.md`
- `docs/CONFORMAINDIC-PILOT-READINESS.md`
- `docs/CP13_QUALITY_AND_APPROVAL_REGISTER.md`
- `docs/CP17-LIVE-READINESS-PROPOSAL.md`
- `docs/CP17-R-LIVE-EXECUTION-RUNBOOK.md`
- `docs/CP17-R-REMEDIATION-REPORT.md`
- `docs/CP17-VR-INDEPENDENT-VERIFICATION.md`
- `docs/CP9_PILOT_HARDENING_EXECUTION_PLAN.md`
- `docs/PHASE1B-PILOT-REPORT.md`
- `docs/RESEARCH5_RECONCILIATION.md`
- `results/.sarvam_account_live.lock`
- `results/exploratory_smoke_attempts.jsonl`
- `results/exploratory_smoke_budget_ledger.json`
- `results/exploratory_smoke_budget_ledger.json.anchor.json`
- `results/exploratory_smoke_budget_ledger.json.lock`
- `results/live_day1_raw_sanitized.json`
- `results/live_day1_smoke.json`
- `results/pilot-report.json`
- `results/pilot_attempts.jsonl`
- `results/pilot_batch1_billing_observation.json`
- `results/pilot_batch2_billing_observation.json`
- `results/pilot_batch3_billing_observation.json`
- `results/pilot_batch4_billing_observation.json`
- `results/pilot_budget_ledger.json`
- `results/pilot_budget_ledger.json.anchor.json`
- `results/pilot_budget_ledger.json.lock`
- `results/pilot_checkpoint.json`
- `results/pilot_probe_billing_observation.json`
- `results/pilot_probe_receipt.json`
- `results/private_backups/PRISM_API_EVIDENCE.original.md`

### Excluded Raw Benchmark Dataset Files (`57`)

- `data/massive-1.1/` — `57` raw Amazon MASSIVE 1.1 dataset/archive files (excluded via `.gitignore`; zero raw utterances included in the public candidate).

*(Transient local Python/OS caches such as `__pycache__/`, `.pytest_cache/`, and `.DS_Store` are likewise ignored and excluded.)*

---

## 6. Complete Public Candidate SHA-256 Checksums (`143` Files)

| # | File | Status | Bytes | SHA-256 |
| ---: | :--- | :--- | ---: | :--- |
| 1 | `.env.example` | tracked-unchanged | 156 | `245393bb0eca7fdd9251f473fce4dfae6c7d4894371ed90275b96c3bb71c43f3` |
| 2 | `.gitignore` | tracked-modified | 1160 | `6d7d71b6327362fb714965fca28c7184266302b56dd2fa4eb587d372c8b7f44e` |
| 3 | `.streamlit/config.toml` | untracked-included | 224 | `85b2107a52298693525d4b8ad96685e15936d6dae0f4bd5cc2c882f369aa0e1f` |
| 4 | `README.md` | tracked-modified | 13577 | `0a943d10431a29b1adb51fbb0306e2f732e93129e0ebd4648cfbdda04bbf563f` |
| 5 | `THIRD_PARTY_NOTICES.md` | untracked-included | 4981 | `15688b8cabd208f5bae22dcfb6f28d0c4f903048f5d4b6767b042b6491908eb5` |
| 6 | `docs/CANDIDATE-P0-PLAN-REVIEW.md` | untracked-included | 7135 | `78e90bbba1679502da7c7689150e1893f4620279c24821c4f79bf8e5cacae607` |
| 7 | `docs/CHECKPOINT_STATUS.md` | untracked-included | 27041 | `55cc35bc45e77410c8f61b242847457676eabf86e9761042f01b1d682c5cb53c` |
| 8 | `docs/CONFORMAINDIC-LANGUAGE-CAPABILITY-MATRIX.md` | untracked-included | 8783 | `f11fd417a65ef2eabfd5aac5d4d98eee34188ab9c0cb488c5865147a575ab8cc` |
| 9 | `docs/CONFORMAINDIC-PRODUCT-IMPLEMENTATION.md` | untracked-included | 10556 | `063c5c4c9381200db0c3904857df16d2e4a2c4e0bee4b4d55710efb5147d255c` |
| 10 | `docs/CONFORMAINDIC-PRODUCT-INTERFACE-HANDOVER.md` | untracked-included | 9022 | `f6195a18a388da8f2daaf694e2cf5c966e649f648966857ecf85ff5b3763c27c` |
| 11 | `docs/CONFORMAINDIC-SCIENCE-IMPLEMENTATION.md` | untracked-included | 4499 | `2fdbe688d731d957be37db955bdcb9ef9fcbbed057e2ec9b083f388a8a1722e3` |
| 12 | `docs/CONFORMAINDIC-SCIENCE-INTERFACE-HANDOVER.md` | untracked-included | 4933 | `3004a822340340406bd229e1da5e1007b0fe7425a4a6030097f4206d5184e34b` |
| 13 | `docs/CONFORMAINDIC-SCIENTIFIC-PREREGISTRATION.md` | untracked-included | 7163 | `82a18262a18f7c1caa48c2c4b6bd7bd3b36f46e31204f5b22e6c6f8bc1a47d40` |
| 14 | `docs/CP12_VERIFICATION_REPORT.md` | untracked-included | 8383 | `d5447c61d16ede3d87dfc8be2a10b215c61628580d8d7fbbb8ee1dd8927a3772` |
| 15 | `docs/CP15-INTEGRATION-REPORT.md` | untracked-included | 9814 | `a787fa6f00dc56ecb6409aed0bba86a0607b7ac3d0e8c6dc402426ac5fc14eea` |
| 16 | `docs/CP16-INTEGRATED-VERIFICATION.md` | untracked-included | 10387 | `755d2fe2deffef14146b2f2e21a44f7283e148b5a8af2e3f23a6f928a511d83a` |
| 17 | `docs/CP17-R-FIXTURE-PROVENANCE.md` | untracked-included | 7809 | `2613fa6fe76ecbf5d7edeec6da03db34f72554de3961939ed542c93f23469df5` |
| 18 | `docs/CP17-R-INDEPENDENT-VERIFICATION.md` | untracked-included | 9559 | `cfced726184d6d041238365bc82a8446d64101301be92826b6014e22c157db8d` |
| 19 | `docs/CP17-VR-OWNER-DECISION-REGISTER.md` | untracked-included | 7802 | `d1febd8fc49163cb10ce4063b4a1a425cecbb179164aa555437826940a03cf71` |
| 20 | `docs/CP17-VR-PROTOCOL-DEVIATION-REGISTER.md` | untracked-included | 12196 | `3fe4d00d1b31ddd2dc97c8606c191c796177d7799733bdb7ff6027dfa7036ec0` |
| 21 | `docs/CP17-VR-REMEDIATION-REPORT.md` | untracked-included | 6031 | `1b78fd20f4dd1c1277b98bf386c50d861d34bbea87a7e9b12b5172f8ee9740db` |
| 22 | `docs/CP17-VR-RESERVE-TEST-PROPOSAL.md` | untracked-included | 11553 | `6dedf2be7086379494f6bf20d43a74352193f6d251cdd9cd79957ca8453be831` |
| 23 | `docs/CP18-ACCESSIBILITY-REPORT.md` | untracked-included | 12023 | `033b4f512037679147c8a659409e634a0d33385103e37dff1a276822232d55d1` |
| 24 | `docs/CP18-DEMO-RUNBOOK.md` | untracked-included | 8874 | `7a0543984f6304c1064137ce7a7bb757454c86eb869087e64c4b20156539a8f1` |
| 25 | `docs/CP18-DESIGN-SYSTEM.md` | untracked-included | 9065 | `faa25ec2eda5cfb56854184b0f1a62a4f726e08100bb9d670a0797409880b19b` |
| 26 | `docs/CP18-FIGMA-DESIGN-MAPPING.md` | untracked-included | 6166 | `32e3b2ee2e6ac7242584fedc52812cf4e6ea991077f9a1f76eedf64bcd680908` |
| 27 | `docs/CP18-IMPLEMENTATION-REPORT.md` | untracked-included | 12042 | `934e55d5538f7cbbc1989d9aaf390cfadbdc2804f0ac4b2ffc000b2b93c6ac14` |
| 28 | `docs/CP18-INDEPENDENT-VERIFICATION.md` | untracked-included | 12776 | `69ffc099e1072cc982d967244df49f2ea01fb11c8b5693be492b562877a8526f` |
| 29 | `docs/CP20-HACKATHON-SUBMISSION-PACK.md` | untracked-included | 7496 | `125f86659e2ff1e1c920f236f8d4d3af800b662090c0443152edba8fbcfcd77c` |
| 30 | `docs/CP20-LIVE-VERIFICATION-PLAYBOOK.md` | untracked-included | 11917 | `033e60c60ab69088cc4f463318a52d842edd5d0ed03b726cf62b0c3c0aa80452` |
| 31 | `docs/CP20-PUBLIC-RELEASE-REVIEW.md` | untracked-included | 6928 | `beb975fa0f4e76b74d60466915b479d3e9f32b73c103ca995b48d19185f84a8a` |
| 32 | `docs/CP20-R-PUBLIC-RELEASE-AUDIT.md` | untracked-included | 14489 | `97b3665cf827c23d6776619ed36298fd1e37a0519303e7deb11f3901c4afa343` |
| 33 | `docs/CP20-R2-FILE-MANIFEST.md` | untracked-included | — | *(self-manifest — compute externally after generation)* |
| 34 | `docs/CP20-R2-VERIFICATION-REPORT.md` | untracked-included | 15452 | `697cdc48c153b275c56a6f2d674ba9a9f42f73b23ae931a17f769bca5648385f` |
| 35 | `docs/CP9_LEAKAGE_RECOUNT_AND_MULTIPLICITY.md` | untracked-included | 27300 | `9c82e8facac25b42a51459c7667a5aacbbc509de01d79bd810f3f4b8ca509e35` |
| 36 | `docs/DATASET_LEAKAGE_RESOLUTION_PROPOSAL.md` | untracked-included | 3927 | `46f307e025b278220eba157c6214b4e9d99f7a5c35d8eceb89bcd033857b12e8` |
| 37 | `docs/DAY2_EXECUTION_PLAN.md` | untracked-included | 5112 | `6238f1750db0b6caae1a9fd91482d89ef70d4c2e7403261aa3ce6920f584bd81` |
| 38 | `docs/DECISION_REGISTER.md` | untracked-included | 8850 | `10e0cb75d84cf2bc4d965ad197a867b305634bca5941d2cf0737d7aa21291c11` |
| 39 | `docs/FINDING_REMEDIATION_MATRIX.md` | untracked-included | 15184 | `1e84a84680e53f73c4f7c199986750f1e3da354f67186c20bb9a5ea1399c09f0` |
| 40 | `docs/INDEPENDENT_MATH_TEST_REPORT.md` | untracked-included | 6580 | `748fb2f2afb3022663bb2e784bf59c595a55c06788483d83c0d4cfafac7d511a` |
| 41 | `docs/MASSIVE_DATASET_AUDIT.md` | untracked-included | 4162 | `f7609c13ac80c80ba5b89fa8643e6b6fe596c781a68948de676f81dcf09ca8ec` |
| 42 | `docs/PILOT_HARDENING_PROPOSAL.md` | untracked-included | 6575 | `9fc4b57d6b6dce7b7e1e4832e8b8103eb978739178cd95ddd48c773f10b8a725` |
| 43 | `docs/PRISM_API_EVIDENCE.md` | tracked-modified | 9702 | `4abaf9450b316a5cd0c1323eb9e9e67c51349558e837c3e15f0e1586f275c872` |
| 44 | `docs/PROJECT_QUALITY_AUDIT.md` | untracked-included | 4992 | `08fae08017997fea0ad1a42c15729b32dc826fd8d83213c310f2ae962b45bdd9` |
| 45 | `docs/PROPOSAL_SEVEN_PRODUCT_INTEGRATIONS.md` | untracked-included | 4112 | `7e06e62f653432534674967e4ffbb8ab0dc1e3a666a8f0601f30904e6251e974` |
| 46 | `docs/PROPOSAL_TEN_LANGUAGE_EXPANSION.md` | untracked-included | 2631 | `f97e7418b634cb3525be1726d69c1dc54d68a4b1411614a50893b1874e98c9b6` |
| 47 | `docs/RESEARCH_PROVENANCE.md` | untracked-included | 4923 | `d5051b0e031ecc93862ed36e84c0af60b985c2238b64b06e38cb747937935286` |
| 48 | `docs/SARVAM_PRODUCT_INTEGRATIONS.md` | untracked-included | 5854 | `c6182b5f8e2bd59f3ce7c91dcad106851a5f79e81a55cd9ec5e168a0d24e195b` |
| 49 | `docs/screenshots/desktop_1440_analyze.png` | untracked-included | 147947 | `84817d0cd1dcf5c1900696086ea89677b67786661d57569006d93a97574533f2` |
| 50 | `docs/screenshots/desktop_1440_evidence_policy.png` | untracked-included | 135624 | `847c812fde993f7576005958429b9e0b21328149aac55443c5f5465233f30910` |
| 51 | `docs/screenshots/desktop_1440_language_lab.png` | untracked-included | 131532 | `4ed5fd336101c3fa5bad50a76ba969e38042ca0f4b4302c328288ebe30e9173c` |
| 52 | `docs/screenshots/desktop_1440_product_readiness.png` | untracked-included | 113744 | `c20806de3fd0aeabc7213a93d8b2227e43687bfb0dfa17951e1a9e4d9a34de2c` |
| 53 | `docs/screenshots/mobile_390_analyze.png` | untracked-included | 80920 | `a663c496dedc32d3fbf526198a80d95ab015e84c669840ccf9c52ecdc1c39b8f` |
| 54 | `pyproject.toml` | tracked-modified | 663 | `9acc485e36d75d4175f9b18294c22ea9049fa4d9b6e195ce1a5a6c19a162fd07` |
| 55 | `requirements.txt` | tracked-modified | 102 | `1d7680a55c4d292630010657065aa93c8a1bcdc52a43d9d910a20d3e15d5ee77` |
| 56 | `results/candidate_frozen_p0_plan.json` | untracked-included | 253346 | `7e21ea98a395a9b4721afd420df161c5f4cb2009fdbd3e5fada67259f5cff29d` |
| 57 | `results/fixtures/fixture_provenance.json` | untracked-included | 4867 | `afda7ba9b9bd3edf3c4935ad4fcd617f99549d7c1cce63966cf6b3b3e6f78d41` |
| 58 | `results/fixtures/synthetic_doc_en_1page.pdf` | untracked-included | 1388 | `e1bf057cd6c4a246e15af73997f9d6c1ad8083686c281c5ca7b2f98be4ef6b16` |
| 59 | `results/massive_1_1_audit.json` | untracked-included | 14564 | `19a7e5245543c633b4f97276cca65ac740ac3a40ad32792f14c50de965f3f600` |
| 60 | `results/massive_1_1_option3_manifest.json` | untracked-included | 73060 | `e91aa6d57831a8e496c056040731f65112ffe57abac3fa8634066e56f7ece809` |
| 61 | `results/pilot_train_manifest.json` | untracked-included | 7431 | `7c27a094d73dc310c4c3aef17a0d1fdc5e3a34549455161e0f8d0177e30992e1` |
| 62 | `specs/CODING-AGENT-HANDOVER-pilot.md` | tracked-unchanged | 3683 | `02c209e2e8604c6ffb189b296d4b6b0298df90813338682812d56f89987d54aa` |
| 63 | `specs/FINAL-execution-specification.md` | tracked-unchanged | 16311 | `708d4c388e82e4c99af99f67a9c4bc7ebb4df13eedacb53da794d5d7e31bfc02` |
| 64 | `specs/SPEC-AMENDMENT-statistical-and-deployment.md` | tracked-unchanged | 4899 | `663dd511355eda1064288acfb804d5750dae9e0b643d7d64bd4c3117f379c1d7` |
| 65 | `src/conformaindic/__init__.py` | tracked-unchanged | 1327 | `9ed5f5d6b9322d763360390959b52d3786db9ff3e86860ca192ed93eb1955e1e` |
| 66 | `src/conformaindic/app.py` | untracked-included | 4621 | `e1c4d5930bfeba24139d518246dc41bc3aeeb6056a4370c0644020e9d129ac08` |
| 67 | `src/conformaindic/app_service.py` | untracked-included | 48895 | `03af75fc36e5da1a42c765b1cfb6c3fbf2ef1c15e3c486ad412dda319d82abf3` |
| 68 | `src/conformaindic/baseline.py` | tracked-unchanged | 5039 | `0b9840e8e1fd1e7897e7f501fde31568287570f51f5ab5aeb0af64e8c0a025f3` |
| 69 | `src/conformaindic/data/__init__.py` | untracked-included | 2251 | `e979ec9b2b1d917e2ec1b7d2a9eb3a6fdd055b7acd74e3e0744d165a22a648c7` |
| 70 | `src/conformaindic/data/app_examples.py` | untracked-included | 30875 | `552d89d5fe2439d593b3d74f9cfa316281f999a8398a848f431e2e7fbc0713c4` |
| 71 | `src/conformaindic/data/cached_pilot_view.py` | untracked-included | 32701 | `0bc4e9a9834a6869ca0188053b4d8afd05963d1c6968741cee005fde9efb951b` |
| 72 | `src/conformaindic/data/languages.py` | untracked-included | 22579 | `1dd528bf88a9a59ec694bde02030abe70d2aee34363dd9b546fbe3a2a740e645` |
| 73 | `src/conformaindic/data/massive.py` | untracked-included | 74128 | `7c1c56bd48877a5dcbf6d9f75cbeb9791362457583f57f8ae65e08fe37352e0f` |
| 74 | `src/conformaindic/data/taxonomy.py` | untracked-included | 4797 | `f64bf45d45d30ad134a8f61c240322ac992e8bb333ae6f9fac30f46b5dc1529f` |
| 75 | `src/conformaindic/demo.py` | tracked-unchanged | 9375 | `36dba4f1c6b78f65a25f5aacf6bd0b3b1041b61ad41d58f0d11dcd6b002de747` |
| 76 | `src/conformaindic/execution_lock.py` | untracked-included | 5829 | `98f7d90e533e3e2bf527355949e6b11eea6f0b44298147ef24c3f45ecc4db51d` |
| 77 | `src/conformaindic/exploratory_ledger.py` | untracked-included | 48014 | `7afa6d6fb1d913aa76cc919136de6e51d5a2f8cca4a8f9010791afe7fb45c256` |
| 78 | `src/conformaindic/governance/__init__.py` | untracked-included | 1717 | `4b75d5671d59679fd47f7244bb1fb97c9d1c2b679ea861592e4c246d5d138af4` |
| 79 | `src/conformaindic/governance/contracts.py` | untracked-included | 25022 | `5d36d2b1b81f3d41189737fc21d819071167f88de00ad5bd016c3eca48afb505` |
| 80 | `src/conformaindic/governance/decision.py` | untracked-included | 20994 | `ae09b6604f34bedddb95e33d4b64593238c4a4dc0b2a6b34d9e9950b8968b923` |
| 81 | `src/conformaindic/governance/integrity.py` | untracked-included | 46021 | `74937ed81d6f5dded6a64218501590298ccbda5f38a048b941c9ad051a40ca6d` |
| 82 | `src/conformaindic/integrations/__init__.py` | untracked-included | 3394 | `e743b2f7205ceb616a4cf5eb917dd2d0e03fe4159dbdbbeba6737ff258afe3ba` |
| 83 | `src/conformaindic/integrations/bulbul.py` | untracked-included | 10736 | `9b07855e8b8780cadc59c70796613ea1de9feb0543feaaa723a26f4088f1d0d6` |
| 84 | `src/conformaindic/integrations/common.py` | untracked-included | 13213 | `56bc188380029d317400400db8946adf8dcf6bc4dcce85860dd9260bc10c2fec` |
| 85 | `src/conformaindic/integrations/dictate.py` | untracked-included | 21544 | `cfddc9e0a24d77edad22f1437a6326e78b5804cf19af0b9b93242729f94b9d32` |
| 86 | `src/conformaindic/integrations/doc_ai.py` | untracked-included | 18562 | `2e5c0c23fde739bfec3c940257a098dc945aed2c90e4e4c3e47eb3ff56f6698d` |
| 87 | `src/conformaindic/integrations/fixtures.py` | untracked-included | 15215 | `b51d7feec69e44a8aeb97267e8f692ed5dcee55912ce067b40180d05550ec5e5` |
| 88 | `src/conformaindic/integrations/prism.py` | untracked-included | 7202 | `12935cf58fb59fd31818f8a41bab0ac0be07d3b2abd8f9dd2f76960d1b14c2e3` |
| 89 | `src/conformaindic/integrations/registry.py` | untracked-included | 7730 | `dc32ee8dcd2a795f38e02043999d7b9b254ae2a5e2681a89078de9e666213041` |
| 90 | `src/conformaindic/integrations/saaras.py` | untracked-included | 9741 | `ea1f3461f0ce8d50e3ccffa598270da972bd1d779316d39e562d44f1cd208ee5` |
| 91 | `src/conformaindic/integrations/sarvam_105b.py` | untracked-included | 14336 | `1202a3da3f065fa77854fbb9867062cbe73b59e81d3f26eafe4db97b7b0edab7` |
| 92 | `src/conformaindic/integrations/token_factory.py` | untracked-included | 9726 | `adae610fcad1b3c2be9659cc22addebec3edee6bd4c697966ce0760a361f3b71` |
| 93 | `src/conformaindic/integrations/translate.py` | untracked-included | 9961 | `efddbe3c69960aaed3588d8ee727247fdae57ce98ef9d6c765134fb8bd31ad22` |
| 94 | `src/conformaindic/prism_client.py` | tracked-modified | 57130 | `bac8d3d47125452abf3c192bc98a8ff71de4b1c7ba2174d8a9f01d9f9b58461c` |
| 95 | `src/conformaindic/scenarios.py` | tracked-unchanged | 6367 | `3a0050aebbd5be83281dc1f43dea2b297674b8353f79d122afae254596e9842a` |
| 96 | `src/conformaindic/science/__init__.py` | untracked-included | 6411 | `f61f176a10f4412ec71594e88f3074f767f2b1b5655609d4449c1ddc2df80a22` |
| 97 | `src/conformaindic/science/baselines.py` | untracked-included | 26581 | `6f10b8cf1a30fb379353b92ad3e4d0eeefe0de5e52659ccb798f2c14f306918d` |
| 98 | `src/conformaindic/science/calibration.py` | untracked-included | 10300 | `96274f9e1ce24e88d8bb9a41c3365c57deb62eff0bf11d404473b7c5bcf3e0c6` |
| 99 | `src/conformaindic/science/conformal.py` | untracked-included | 16927 | `13990732bddb7a9d6243f087c28ec05e0d62a35f6275fc230b446aa9bad696eb` |
| 100 | `src/conformaindic/science/metrics.py` | untracked-included | 12299 | `0403ededa322366c3a527e3b5b228cc2a3f777508de0556041d6f1cd8c69fed8` |
| 101 | `src/conformaindic/science/p0_evidence.py` | untracked-included | 7606 | `aca1047c061d7ce2ebd7820d25c4d5f11d106bf5d8db512af7ad908687e6bf27` |
| 102 | `src/conformaindic/science/p0_protocol.py` | untracked-included | 50234 | `c60955271faf1ed40ac0c67b5c9cc227442eaa8be5c14d0ae20c119ff97ca049` |
| 103 | `src/conformaindic/science/probability.py` | untracked-included | 25398 | `f3bbcbbc919d60d0cca5d16770c791815dc3f28a9166f2a71c919b758a8847d8` |
| 104 | `src/conformaindic/science/selective_risk.py` | untracked-included | 42768 | `643a5bb91f2c5500b1e3c534475eb7a0ab14e920040727ed5c8e3f7d0fa1a746` |
| 105 | `src/conformaindic/science/synthetic.py` | untracked-included | 9175 | `a046a4685c7cec4ef8583a99c6d2f7173c169ed2f2ddec9bc7e96c50e0b65794` |
| 106 | `src/conformaindic/ui/__init__.py` | untracked-included | 1484 | `eaa7ef63b1f566978f007bfa3dbc27f8c7d66df92e6191cbaca3292781c79d58` |
| 107 | `src/conformaindic/ui/components.py` | untracked-included | 18053 | `e0d0832ece9d8f9e861a6bb87cfc3c211030c4f040c3040028dfd2e35559204c` |
| 108 | `src/conformaindic/ui/observatory_views.py` | untracked-included | 38624 | `c8ea8c28ae2da2071a7f117a73cead67b6086703c018336b2843c1bcf8a578ef` |
| 109 | `src/conformaindic/ui/theme.py` | untracked-included | 34097 | `b2f0cbce5db31ccb9c44de07ca293a0019d67193a476a7f73c0011095db06fe5` |
| 110 | `src/conformaindic/ui/workbench_views.py` | untracked-included | 43768 | `e0617f7261370e32d02ce22237f649578b2fa8c025e4069749db656e917ea3c0` |
| 111 | `src/conformaindic/validation.py` | tracked-unchanged | 7446 | `26dbb741cfc66901119d328bc99c4a5579146411fff4d3bc3589f48476b0da8b` |
| 112 | `src/exploratory_smoke.py` | untracked-included | 58339 | `aeb3cc9110b54529c2a986ef74cf3598b2014ad5dfd264f0533353752d9fe524` |
| 113 | `src/pilot.py` | tracked-modified | 94957 | `cf04fb215d3e03b1e93e70e9e66955a803b15645faa72d3074a62222f046de5e` |
| 114 | `streamlit_app.py` | untracked-included | 1110 | `a6ae1c131f69972ab7ec4c035237135b94262a8ae7fbd4ad19151c06a1384c8f` |
| 115 | `tests/p0_fixtures.py` | untracked-included | 3035 | `923ad97a9d50c73bdde122d63e44ecfd9c4fbde9fc7822bd180b113a03498845` |
| 116 | `tests/test_a1_acceptance.py` | untracked-included | 14154 | `28958ee3c7cca3f70d371093bb3d4b72e5d9c6899c6399d957adb9fc8c1b27d7` |
| 117 | `tests/test_app_and_service.py` | untracked-included | 4003 | `15c6785458a3f3352e87d923dc4aae336e0ab972d7313bf578e4b0a6699aab02` |
| 118 | `tests/test_baseline_and_demo.py` | tracked-unchanged | 4654 | `ac4d570b90c7228ba8d99c579845424df93545282868deecdb8574d287ea2086` |
| 119 | `tests/test_cp10_adapter_security_adversarial.py` | untracked-included | 24784 | `1fbb8e395def288d0a77c1ac89bbca66971a34d24709b272581b8d80926947ca` |
| 120 | `tests/test_cp15_integration.py` | untracked-included | 15953 | `fb02afec1e2896fd80c6c169305d24d871ba268c53286bb3374e91345c064357` |
| 121 | `tests/test_cp17r_endpoint_and_docai.py` | untracked-included | 26761 | `42ef780bdd6de3b2ced5073e1983a5e795b44132a7dca96e1a37bd1eac7af74c` |
| 122 | `tests/test_cp17r_exploratory_runner.py` | untracked-included | 40136 | `33798b8853846a81efa1a9498e4b1e71894b5ea68f67cadf4fa0830e1c03acc7` |
| 123 | `tests/test_cp17r_probe_and_ledger.py` | untracked-included | 38405 | `c4afa946bf5a730b97636ef0c2e5aae3bffc3e4e0c51d16470bc340219944989` |
| 124 | `tests/test_cp17vr_cached_pilot_view.py` | untracked-included | 19953 | `753e1dee191e2a1de13d6f50a997da36300da2d926a23212eae93041c8dfadb0` |
| 125 | `tests/test_cp17vr_evidence_integrity.py` | untracked-included | 12336 | `3de0cb75c580e9e3d7f859d609e9afdf19fb9791c9fbdacbf6435bafa1e17609` |
| 126 | `tests/test_cp18_command_center.py` | untracked-included | 27533 | `189e9b011477696565ea55d525f72ed06aa619b1f94b53d004e93fcc6d4ea475` |
| 127 | `tests/test_cp20r_public_release.py` | untracked-included | 6764 | `2735360740952c958508463ea5ecfe7edb6b26a0b060b882897632884a303033` |
| 128 | `tests/test_cp8_governance_adversarial.py` | untracked-included | 36247 | `c069bb972a0fe7d2457f9f323d76a4d0205746d78935f2d5e89f43bcd39b99c5` |
| 129 | `tests/test_cp8_statistical_adversarial.py` | untracked-included | 39355 | `6242e0d235e78967414049bf29ef7ace101ff9e3359f000d2fa11c57d97a4f32` |
| 130 | `tests/test_cp9_leakage_and_hygiene_readonly.py` | untracked-included | 10810 | `bc9981904c6e4cdcb527d41ca7aa71f1b5140b1cbd4d175409a5d4f1cd226e8f` |
| 131 | `tests/test_dataset_and_multilingual.py` | untracked-included | 4795 | `0a377e4e61622fb9ad9348d05377cb9edcfed1e3e021afb49c05a9277f5ab009` |
| 132 | `tests/test_governance_a1_a2.py` | untracked-included | 13599 | `81460a48d0147b6fc88aceac233bc1fa0f44ae09cf7cf2a2da773455e7f6a6be` |
| 133 | `tests/test_integrations_7products.py` | untracked-included | 22612 | `425ddb330fa559e5cb2060bb84005fdbd0b59e6c892411ab93b162c3f2e3e8a0` |
| 134 | `tests/test_p0_protocol_and_receipts.py` | untracked-included | 7479 | `0110ce3b6316a6efa88ce2ba802fe9be0b9615a7f8c21cd5ff969672bdb5618b` |
| 135 | `tests/test_p0_science.py` | untracked-included | 12158 | `01df1b684dd495d51ae3a6ea596a561aebb51034625a8ec2fb9035836ec46c13` |
| 136 | `tests/test_p1_dataset_leakage.py` | untracked-included | 23939 | `86279ee99f7ed8873faf3507a45ea61e07e7e5d7b2690d8da4076f7a17aee28a` |
| 137 | `tests/test_p2_pilot_hardening.py` | untracked-included | 34684 | `da66f30837ab10464b052742784b2d4ae0f2ae76a4535d446a2573f91e3914cf` |
| 138 | `tests/test_p3_dictate_and_workflows.py` | untracked-included | 23810 | `906f0c52eefb70b3f503a867766026537a8bea78c2bbaab3bfe91085334e05fa` |
| 139 | `tests/test_p4_p5_multilingual_app.py` | untracked-included | 10745 | `3d37af47781fec8c379d426569cce297643cfce5eeb23e5b28b88a51ceb63465` |
| 140 | `tests/test_pilot_checks.py` | tracked-unchanged | 3528 | `f5b8c73b1b90590faac4a4d4d5045be2e9a2e7dfce6b1c0f69300d8ea721b02c` |
| 141 | `tests/test_research5_math_acceptance.py` | untracked-included | 27855 | `2f4cdcdfec01dc5b17f16feac324777f74aed38dd1eeaa167b3dada4dd30a43a` |
| 142 | `tests/test_science_engine.py` | untracked-included | 14013 | `136f572d4ff11209846eabc107899c31cb496650aae8537fe47cbc4bfb9cd2ba` |
| 143 | `tests/test_validation.py` | tracked-unchanged | 11367 | `c221176ec3c42d6ba9a50b410fe51a18e4ab32fd1d28a9ddc69f3009314e99d8` |
