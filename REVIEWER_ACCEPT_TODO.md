# REVIEWER_ACCEPT_TODO — ACL/ARR 제출을 위한 P0/P1/P2

> 대상: `paper/main.tex` → `paper/acl_main.tex` (ACL 2027, ARR long paper, anonymous `[review]`).
> 기준 커밋: 이 파일이 추가된 커밋 (아래 "이번 라운드 변경" 참조).
> 원칙: **이 저장소에 커밋된 데이터로 다시 계산·재분석할 수 있는 것은 이 라운드에서 즉시 반영**했고,
> **새 데이터·유료 API·GPU·사람 주석이 필요한 것만 여기에 남겼습니다.** 새 수치를 만들어 넣지 않았습니다.

---

## 0. 현재 상태 요약

| 항목 | 상태 (실측) |
|---|---|
| 본문 8쪽 / 총 페이지 | 37쪽, A4, Times, Type 3 없음, 메타데이터 비어 있음, 초록 196단어 (`check_submission.py` 통과) |
| Limitations / Ethics | 둘 다 존재, 본문은 8쪽에서 종료, Limitations는 9쪽 첫머리 |
| 익명성 | `acl_main.tex`에 저자명·이메일·소속·개인 URL 0건, PDF Author/Title 비어 있음, 아티팩트 zip 식별 문자열 0건 |
| 폭 초과 / 미정의 참조 | Overfull hbox 0건, `??` 0건, `ink_audit` 텍스트 블록 밖 0건 |
| 참고문헌 | 46편(2025–2026 최신 연구 13편 추가), arXiv/Crossref/Anthology 대조 불일치 0건 (`tools/check_refs.py`) |
| 테스트 | `pytest` 144 통과 · 3 skip, `truthprint selftest` 통과 |
| 제목 | **Truthprint: Meaning Entropy, Not Tag Length, Bounds Authenticated Semantic Provenance Under Translation** (2026-12-18 변경; OpenReview 제목도 같이 바꿔야 함) |
| 이론 | 부록 I에 Lemma 1–3·Corollary 1(필드 가법성, 플러그인 편향, 정확한 태그 길이, 1비트 손실 예산)과 실측 대조표 `paper/results/floor_refine.md` 추가 (2026-12-19; 새 실험 0건) |

**리뷰어 예상 평가(핵심 실험은 그대로; 서사·이론-실험 연결·소거 분석 보강)**

| 축 | 예상 | 근거 |
|---|---|---|
| Soundness | 3 / 4 | 수치가 모두 커밋된 원자료로 재현되고, 게이트·파생 재분석·한계 공개가 촘촘함. 다만 데이터가 닫힌 도메인 합성 템플릿. |
| Excitement | 2 / 4 | 살아남는 메커니즘이 "정보 추출 + HMAC 태그 + 원장"이라 store-and-verify의 구조화 버전으로 읽힘. in-text 워터마크는 음성 결과. |
| Overall | 2.5–3 / 5 | Findings는 가능, main track은 P0 없이는 어려움. |

**예상 거절 사유(심각도 순)** — ①닫힌 도메인 합성 데이터(추출기가 말뭉치 어휘 공유) ②새로움(저장·검색 방어의 구조화 버전) ③기준선 공정성(SynthID 평균 g-값 판정, 0.5B 생성기 1개, SemStamp 자체 재구현) ④재샘플링 의존(1회 샘플 우위는 독일어만) ⑤사람 평가·자유 편집·대규모 공격 부재 ⑥형식 분석이 교과서적.

> **2026-12-18(2) 반영**: ①은 LLM 생성 오픈 도메인 120문장 + 독립 LLM 추출기 + 대형 모델 교차검증으로 **부분 완화**(사람 주석 실제 코퍼스는 여전히 필요), ③의 생성기 단일 의존·⑤의 LLM 자유 편집/번역/패러프레이즈 부재는 실측으로 **부분 해결**(사람 편집·사람 평가·공식 베이스라인 재현은 미해결). 상세는 아래 M–Q행.

---

## 0.1 2026-12-19 탑티어 리뷰(80/100·추천) 감점 요인 대응 — 새 실험 0건, 커밋된 결과의 파생

| # | 리뷰 감점 | 반영 | 근거 |
|---|---|---|---|
| R1 | 창의성 24/30 — "구조적 정보 추출 + HMAC 조합의 응용" | §7.1에 **Proposition 1(메트릭 공은 두 코너를 동시에 못 잡는다)** 신설: 반경 r 규칙은 번역 궤도를 덮으면 그 안의 단일필드 편집을 받아들이고, 반지름을 줄이면 생존이 죽는다. §1·§5·기여 목록·§7.1에서 문제를 **불변-동치류 채널 설계(계약이 채널 알파벳, 태그는 클래스 내부 분리) + Proposition 4의 엔트로피 하한**의 결합으로 재정식화. 실측 (생존, 변조거부) 평면: tuned SimHash (0.998, 0.005), exact hash (0.003, 1.000), typed (1.000, 1.000) (Table 13) | `paper/main.tex` §1·§5·§7.1·Prop 1, App. Q |
| R2 | 실용성 24/30 — 닫힌 도메인 비중, 오픈 도메인 패러프레이즈 0.042 | §8.4에 **계층형 계약(tiered contract)** 설계 함의 추가: 폐쇄 범주 4개 = **category tier** ($H_2$ 6.86 bits, $f$ 8.6e-3, 번역 0.758·패러프레이즈 0.675, 문서 귀속 1.000/1.000), 개방 렉심 3개 = **entity tier** ($H_2$ 17.7/27.4 bits, $f$ 5.6e-9, 번역 0.360/0.202·패러프레이즈 0.042/0.017). 시스템 end-to-end 평가가 아닌 설계 함의임을 명시 | `paper/main.tex` §8.4 "A tiered contract" |
| R3 | 통계 검증 부재 | `eval_paired_stats.py` → `paper/results/paired_stats.{json,md}`: 73개 쌍별 대조(7개 family), 정확 양측 McNemar(로그 공간), 문서 클러스터 부트스트랩 95% CI(2,000회, seed 20261219), 불일치 쌍 OR, Cohen's h, Holm 보정. 본문 §8.3 한 문장 + **부록 T(Table 31)**. `tests/test_paired_stats.py` 8건 (144 통과·3 skip) | `code/scripts/eval_paired_stats.py`, `code/tests/test_paired_stats.py`, App. T |
| R4 | SynthID 비교 공정성(0.5B 생성기) | Limitations에 **"Scope of the token-watermark comparison"** 문단: 0.5B 단일 생성기(CPU), SynthID는 학습/Bayesian 판정기가 아닌 평균 g-값, Truthprint만 최대 4회 재샘플(1회 샘플：0.160/0.180/0.660, 독일어만 명확히 우위), KGW 원점수 미커밋. 공정 비교 조건(≥7B 생성기·공식 학습 판정기·동일 재샘플 예산)은 미실행임을 명시 | `paper/main.tex` Limitations |

게이트(실측): `make_acl_source.py --check` OK, `check_submission.py` **37쪽·A4·Times·Type3 0·본문 8쪽 종료(Limitations 9쪽 첫머리)·`??` 0**, Overfull/Float/undefined 0, `ink_audit` 0, `check_refs` 46편 0 불일치, `pytest` 144 통과·3 skip, `aclpubcheck` 기존 MARGIN 외 신규 0.

---

## 1. 이번 라운드(2026-12-17)에 즉시 해결한 것 — 새 실험 없이 커밋된 결과의 파생

| # | 문제 | 조치 | 근거 파일 |
|---|---|---|---|
| A | **재현 불가능한 수치 1건**: 본문이 id-free 쌍당 오귀속을 "독립성 예측 1.1×10⁻⁵에 근접"이라 했지만 그 1.1×10⁻⁵를 만드는 모형이 어디에도 없었고, 부록의 이항 상한 7.1×10⁻¹⁴와 8자리나 어긋나 보였음 | 계약 충돌 모형을 명시적 스크립트로 커밋: `q = 1-(1-f)^n`, 문서 규칙 = 이항 꼬리. n=16에서 **1.1×10⁻⁵** 예측, 측정 **5.1×10⁻⁶**(3.0×10⁷쌍) → 모형이 약 2배 **과대예측**(안전한 방향)임을 명시 | `code/scripts/eval_scale_model.py`, `paper/results/scale_model.{json,md}`, 부록 "Analytic scaling..."·Table `tab:scale` |
| B | 본문이 "2^-τ가 언제 구속되는지"를 **부록 M(구현)**으로 약속했지만 그 부록에 해당 분석이 없었음(끊긴 포인터) | 계약 충돌 바닥과 엔트로피 크로스오버를 실제로 서술하는 부록 절 신설(|C|=192, H=7.42b, H₂=7.29b, 쌍별 충돌 5.15×10⁻³ vs 균등 5.21×10⁻³, V\*=9.0×10⁷/3.0×10⁷/3.2×10³) | `paper/main.tex` `app:floor`; 수치 출처 `paper/results/semantic_fp.md` |
| C | 문서 길이·원장 규모에 따른 **특이성 스케일링**이 미보고 | 4/8/16/32문장 × 3계약 예측표 + "예상 오귀속 1건이 생기는 원장 크기"(890 / 4,450 / 89,000문서) + H3 상태에 반영 | `tab:scale`, `app:scale`, `code/tests/test_scale_model.py` |
| D | §8.4가 **숫자로 가득한 단일 문단**(리뷰어 가독성 지적) | 3개 라벨 문단(Id-addressed attribution / Contract width / Id-free search)으로 분할, 8쪽 유지 | `paper/main.tex` §8 |
| E | 변조 거부가 **필드별로 어디가 약한지** 미보고(집계 0.002만) | 필드별 오수락 표(코어6: polarity 4/600, attribution 2/600, quantity 1/600, agent·time 0/600; 계약 밖 patient/modality/causation 0.735~0.768, full9에서 0.000~0.045) | `tab:tamperfield`, `paper/results/edited_tamper_eval.md` |
| F | 부록에 인용한 파생 스크립트가 **아티팩트 README 명령 목록에 없었음** | `eval_doc_rule.py`·`eval_field_errors.py`·`eval_semantic_fp.py`·`eval_scale_model.py` 추가 | `tools/make_anonymous_artifact.py` |

### 2026-12-18 추가 반영 — ACL Best Paper 기준 재정비 (새 실험 없음, 커밋된 결과의 파생)

| # | 문제 | 조치 | 근거 파일 |
|---|---|---|---|
| G | **첫 페이지 훅과 핵심 명제 부재**: 제목·초록·서론이 방법 설명은 하지 않되 "무엇이 놀라운가"를 한 문장으로 말하지 않음 | 제목을 명제형으로 변경("Meaning Entropy, Not Tag Length, Bounds …"); 초록을 질문→두 갈래 답→법칙(계약 엔트로피가 하한) 구조로 재작성(198단어, 정직한 음성 결과 유지); 서론에 \emph{What survives translation is not a watermark} 문단과 정보이론→암호학 순서의 법칙 문장 추가; 결론을 같은 메시지로 마무리 | `paper/main.tex`, `paper/make_acl_source.py` |
| H | **형식-실험 연결 부재**: 계약 충돌 하한이 부록의 수치뿐이고 정리·증명이 본문에 없음 | Proposition 3(계약 충돌 하한 + 엔트로피 크로스오버)과 증명 스케치를 §5.2에 추가, 실측 검증 문단(5.15e-3 vs 2^-32, 1.1e-5 예측 vs 5.1e-6 측정, τ=8→64 불변)과 연결 | `paper/main.tex` `prop:floor`, `app:floor`, `app:scale` |
| I | **메커니즘/소거 분석 부재**: 세 계약만 있고 "어느 필드가 무엇을 사는가"가 없음 | `eval_contract_ablation.py` 신설: core6의 leave-one-out 6종 + add-one(patient/modality/causation) + full9를 같은 원자료로 재채점 → 하한·H₂·TPR·귀속·원장 규모 표(Table `tab:ablation`), 필드 오류 상관(최대 \|φ\|=0.099), 다수결 경계 취약성(아랍어 9/50이 정확히 8/16 → 0.90→0.72), τ 민감도. 본문 §8.4에 "Which fields buy what" 추가 | `code/scripts/eval_contract_ablation.py`, `paper/results/contract_ablation.{json,md}`, `code/tests/test_contract_ablation.py`, `app:ablation` |
| J | **predicate 변조 미평가의 불투명성**: core6는 6필드인데 변조 표는 5행(템플릿이 predicate를 하나만 생성) | 본문 §8.4와 `tab:tamperfield` 캡션에 "편집 가능한 5필드, 템플릿은 predicate 편집을 생성할 수 없음" 명시. P1에 해당 공백 항목 추가 | `paper/main.tex` |
| K | **Fig. 1이 결과를 말하지 않음** | in-text 경로에 "1/4,800 survive real MT" 주석, 캡션에 0.90–1.00 귀속·0.998 변조 거부·하한 5.2×10⁻³(2⁻³² 아님) 명시 | `paper/main.tex` Fig. 1 |
| L | **빌드 동기화 깨짐**: HEAD 3838d0f가 `acl_main.tex`만 직접 고쳐 `make_acl_source.py --check` 실패 상태였음 | 해당 문장을 `main.tex` 결론 재작성에 흡수하고 `acl_main.tex`를 소스에서 재생성(동기화 OK) | `paper/make_acl_source.py --check` |

### 2026-12-18(2) 추가 반영 — 오픈 도메인 · 대형 모델 LLM API 실측 (리뷰어 예상 거절 사유 ①③⑤ 대응)

실제 API(Gemini 3.1/3.5/3.6 Flash, OpenRouter 경유 gpt-oss-120b·Llama-3.3-70B·Nemotron-3-Ultra-550B)로 실행한 새 벤치마크를 추가하고, 원자료·캐시 추출·채점기·논문 수치를 커밋했습니다. 새 수치를 지어내지 않았고, 모든 표는 `paper/results/open_domain.json`에서 오프라인 재계산됩니다.

| # | 문제(리뷰어) | 조치 | 근거 파일 |
|---|---|---|---|
| M | **① 닫힌 도메인 합성 템플릿 · 추출기 어휘 공유** | 오픈 도메인 자연문 벤치마크 신설: 12개 주제 × 10문장 = **120문장**, 개방 어휘(agent/patient/predicate가 자유 텍스트; 고유 110/119/41), 6개 범주 필드는 동일 스키마. 작성자는 **두 대형 생성기**(`openai/gpt-oss-120b` 117B, `meta-llama/llama-3.3-70b-instruct` 70B). 추출기는 어휘를 공유하지 않는 **별도 LLM**(`gemini-3.1-flash-lite`, 5개 언어 입력→영어 정규값)이며, 6문장 부분집합을 **`gemini-3.6-flash`(thinking)** 와 **`nvidia/nemotron-3-ultra-550b-a55b`(550B)** 으로 교차 검증. `gpt-oss-120b`(생성) vs `gemini-3.5-flash-lite`(공격) vs `gemini-3.1-flash-lite`(추출) 역할 분리. | `code/scripts/eval_open_domain.py`, `code/truthprint/open_domain.py`, `code/tests/test_open_domain.py`, `paper/results/open_domain/` |
| N | **⑤ 자유 편집·번역 공격 부재** | 공격 모델(`gemini-3.5-flash-lite`)이 **자유 패러프레이즈**, **한/중/독/아랍어 자유 번역**, 9개 필드 전체에 걸친 **자유 단일필드 편집**(필드당 13–14개, 선택지는 대안 범주 또는 벤치마크 자체 구의 풀)을 생성. 편집은 계약 내/외를 분리 보고(계약 내 오수락 core6 0.062, full9 0.050; 계약 외는 설계상 수용 0.750). 사람 편집·요약·짜깁기는 여전히 미평가. | `paper/results/open_domain/04_edits.jsonl`, `paper/results/open_domain.md` |
| O | **③ 0.5B 생성기 단일 의존** | 생성기 2종(117B, 70B) + 추출기 3종(30B급 Flash-Lite, thinking Flash, 550B MoE) + 공격자 1종(3.5 Flash-Lite)으로 교체·교차 검증. 6문장 부분집합에서 세 추출기 모두 clean 0.833/0.833, Korean 0.500·0.333·0.500, 자유 패러프레이즈 0.000, 계약 내 편집 3/3(core6)·6/6(full9) 거부로 일치. | `paper/results/open_domain.md` (Cross-generator / Subset) |
| P | **엔트로피-충돌-번역 견고성 정리의 오픈 도메인 실측(Proposition 3)** | 계약 폭 4단계 실측: cat4(닫힌 범주 4개) f=8.60e-3, H₂=6.86 bits; cat6 f=1.23e-3, 9.67 bits; core6 f=4.66e-6, 17.71 bits; full9 f=5.62e-9, 27.41 bits (닫힌 템플릿 core6 5.15e-3·7.29 bits와 대비). id-free 교차문장 오일치 false match: cat4 817/85,680 (9.54e-3), cat6 202/85,680 (2.36e-3), core6·full9 **0/85,680** — 예측 f와 일관. full9는 $V^*{=}174$ per open field로 $2^{-32}$ 경계 근접(실측 유효 어휘 97/118/19). | `paper/main.tex` §8.5, Table `tab:opendomain`, `app:opendomain`, `paper/results/open_domain.json` |
| Q | **오픈 어휘 렉심의 취약성(정직한 한계)** | 번역에서 닫힌 범주(cat4)는 0.758 (문서 귀속 1.000; clean-실현 92문장 조건부 0.924–0.989)로 견고하나, 정확한 개방 어휘(agent/predicate)는 동의어·번역 표기 차이로 core6 0.342–0.417, full9 0.158–0.267, 자유 패러프레이즈 core6 0.042로 떨어짐. 정직하게 한계로 명시하고, 현재 구현의 *realization drift*(clean core6 0.767)도 공개. | `paper/main.tex` §8.5, App. `app:opendomain`, Limitations |

**재현(오프라인, 키 불필요)**: `cd code && python3 scripts/eval_open_domain.py --stage score --work ../paper/results/open_domain` → `paper/results/open_domain.{json,md}` 와 Table `tab:opendomain` 수치 재계산. API 재생성은 `--stage specs|write|attack|extract` (키는 환경변수로만 주입, 저장 안 함).

---

## 2. P0 — 이것이 없으면 ①②③④가 그대로 남습니다 (저자 실행 필요)

| # | 항목 | 왜 P0인가 | 완료 기준 | 준비된 것 / 필요한 것 |
|---|---|---|---|---|
| P0-1 🔬 | **열린 도메인 실텍스트 end-to-end** | 거절 사유 ①②의 핵심. 현재 열린 문장 증거는 16문장 파일럿뿐 → **2026-12-18(2) 라운드에서 LLM 생성 오픈 도메인 120문장 + 독립 LLM 추출기 + 대형 모델 교차검증으로 부분 해결**(M/O/P/Q행). 남은 것: 사람이 9필드 주석한 **실제 라이선스 문장 200+**와 사람 품질/의미보존 평가 | 노트북 `handoff/Truthprint_W5_NeuralParser_Kaggle.ipynb`(API/CPU), 스키마 `handoff/W5_SCHEMA_KO.md`, 주석 CSV 형식 `handoff/samples/04_human_factuality.csv`; 새 벤치마크는 `eval_open_domain.py` |
| P0-2 🔬 | **같은 원문 비교의 공정성** | 거절 사유 ③④. 현재 SynthID는 평균 g-값 판정(원문 TPR 0.200), 생성기는 Qwen2.5-0.5B 하나 | (i) 7B급 생성기에서 같은 프로토콜 재실행, (ii) SynthID-Text **학습/Bayesian 판정기**로 원문 TPR을 정상 수준(≥0.9)으로 확보, (iii) 토큰 워터마크에도 같은 재샘플링 예산을 주거나 1회 샘플을 주 결과로 보고 | 노트북 `handoff/Truthprint_W4_Baselines_Kaggle.ipynb` + `handoff/KAGGLE_W4_STEPS_KO.md`, 채점기 `code/scripts/eval_baselines_real.py`. 필요한 것: **GPU(T4/A100)** |
| P0-3 🔬 | **사람의 자유 편집 변조** | "템플릿 재실현 또는 소형 LLM 재작성"이라는 한계가 매 라운드 지적됨 → **LLM 자유 편집(9필드 전체, 계약 내 거부 core6 0.938 / full9 0.950)은 2026-12-18(2) 라운드에서 실측**(N행). 남은 것은 **사람** 편집 | 사람 2인이 사실 하나를 바꿔 자유롭게 다시 쓴 문장 **200+** → 번역 후 core6/full9 오수락 보고(현재 0.002/0.011과 비교) | 스크립트 `code/scripts/eval_llm_edited_tamper.py --stage score`가 같은 형식의 파일을 그대로 채점. 필요한 것: **사람 편집 200문장** |

---

## 3. P1 — Accept 확률을 실질적으로 올립니다 (실험)

| # | 항목 | 현재 값 | 목표 |
|---|---|---|---|
| P1-1 🔬 | 신경 방어 확대 | GPT-4o-mini N=40, Llama-3.3-70B N=10, 로컬 1.5B N=100(실패) → **오픈 도메인에서 117B/70B 생성기 + 3개 대형 추출기(Flash-Lite·3.6 Flash·550B MoE) 교차검증 실측(부분; 추출기 1개는 전판, 2개는 6문장 부분집합)** | N≥200, 시드 2개 이상, 7B급 이상 모델, **DIPPER류 패러프레이저** 및 판정기 표적 적대적 패러프레이징 추가 (`code/scripts/eval_neural_defense.py`, 캐시 재채점 가능) |
| P1-2 🔬 | 사람 품질·의미보존 평가 | GPT-2 perplexity 프록시만 | 검증본·원본·KGW·SynthID 각 100문장 3점 척도(유창성·의미보존), CrowdFlower/자체 2인 + κ |
| P1-3 🔬 | 고엔트로피 원장 규모 | 템플릿 생성기로 10⁵까지 | 실제 텍스트 원장 10³–10⁵에서 id-free 오귀속. 지금은 모형(부록 `app:scale`)이 890문서에서 첫 오귀속을 예측 |
| P1-4 🔬 | 지연·비용 | 측정 없음 (RQ5는 perplexity만) | 문장당 Stage-2 추출 1회 + HMAC 1회의 실측 지연(1코어, 하드웨어 명시), 원장 조회 O(N) MAC의 실측 처리량 |
| P1-5 🔬 | 공식 기준선 구현 | SemStamp 자체 재구현, KGW 자체 구현 | MarkLLM(`pan2024markllm`) 또는 저자 공개 구현으로 SemStamp/SIR/SWAN 1개 이상 재현 |
| P1-6 🔬 | 요약 공격(H5) | 미평가 | 뉴스 200문장 → 3문장 요약 후 잔존 문장율·문서 귀속(붕괴 예상; 정직한 음성 결과도 가치) |
| P1-7 🔬 | 짧은 문서(H3) | 16문장만 측정 | 1–4문장 문서에서 own-attribution과 오귀속 실측(현재 부록은 모형 예측 2.4×10⁻³/쌍) |
| P1-8 🔬 | 문서 짜깁기(splicing) | 서술만 있음 | 두 출처 문장을 섞은 문서에서 문장별 판정이 실제로 노출되는지 100문서 실험 |
| P1-9 🔬 | predicate 변조(predicate는 core6 보호 필드이지만 실측 변조 집합에 없음) | 템플릿이 predicate를 FIX 하나만 생성해 편집 불가; 현재 core6 변조 거절 수치는 5개 필드만 덮음 | 다른 predicate 값을 가진 텍스트(또는 열린 도메인)에서 predicate 단일필드 변조를 재번역해 거절률 측정 |

---

## 4. P2 — 쓰기·형식 (결과가 들어오면 함께)

| # | 항목 | 메모 |
|---|---|---|
| P2-1 ✍️ | P0-1 결과 반영 시 in-text carrier·Prop. 2를 더 부록으로 내리고 그 자리에 열린 도메인 결과 배치 | 본문 8쪽 확보용. 현재 여유 0줄 |
| P2-2 ✍️ | 부록 26쪽 중 진단 시뮬레이션(App. G) 축약 | 리뷰어가 "부록이 길다"고 지적. P0 결과가 들어오면 우선 삭제 후보 |
| P2-3 ✍️ | Table 1(matched-FPR) 캡션에 CI 폭 명시 | 값은 `paper/results/semantic_baselines_nllb800.json`에 있음(1.000의 95% 하한 0.987). 본문 여유가 생기면 1줄 추가 |
| P2-4 ✍️ | 형식 분석(Prop. 1–2)을 "표준 환원"이 아니라 **계약 충돌 바닥과의 관계**로 재배치 | 부록 `app:floor`가 이미 그 역할의 절반을 함 |

---

## 5. 제출 직전 저자 확인 (⚙️/✍️, 대신 못 함)

1. **OpenReview 제목·초록**: PDF와 **글자 단위로 동일**하게 입력 (제목: "Truthprint: Meaning Entropy, Not Tag Length, Bounds Authenticated Semantic Provenance Under Translation" — 2026-12-18에 바뀌었으므로 OpenReview 제목도 갱신).
2. **Responsible NLP Checklist A4**: 코드·원고 정비에 AI 도우미를 사용했으므로 사실대로 고지.
3. **익명 아티팩트 업로드**: `cd paper && python3 ../tools/make_anonymous_artifact.py` → `dist/truthprint-anonymous-artifact.zip` (검증: 식별 문자열 0건, 174+ 파일). `--self-test`는 `make`와 `pdflatex`가 있는 로컬에서.
4. **저장소 공개 여부**: "Truthprint"로 검색하면 GitHub 저장소가 나옵니다. 심사 기간 비공개 전환 여부 결정.
5. **`aclpubcheck` 재실행**: `pip install aclpubcheck && aclpubcheck paper/acl_main.pdf` (글꼴·쪽수·용지). 이번 라운드에서도 Times/Type3/쪽수 게이트는 통과.
6. **ARR 정책**: 프리프린트·동시 투고 금지 확인, `paper/nature/` 보관본은 제출하지 않음.
7. **로컬 최종 빌드**: `cd paper && make acl && make check && make audit && make refs` (이 환경은 `make`/poppler가 없어 동등 명령으로 대체 실행했음).

---

## 6. 재현 명령 (이번 라운드 추가분)

```bash
cd code && pip install -e ".[dev]" && pytest -q          # 123 passed, 3 skipped
python3 scripts/eval_open_domain.py --stage score --work ../paper/results/open_domain   # 오픈 도메인 표·수치 오프라인 재계산
python3 scripts/eval_scale_model.py                       # paper/results/scale_model.{json,md}
python3 scripts/eval_contract_ablation.py                 # paper/results/contract_ablation.{json,md}
python3 scripts/eval_semantic_fp.py                       # paper/results/semantic_fp.{json,md}
python3 scripts/eval_doc_rule.py                          # paper/results/doc_rule_prediction.{json,md}
python3 scripts/eval_field_errors.py ../paper/results/realmt_b2
cd ../paper && python3 make_acl_source.py && pdflatex acl_main && bibtex acl_main && pdflatex acl_main && pdflatex acl_main
python3 tools/check_submission.py acl_main.pdf && python3 tools/ink_audit.py acl_main.pdf
```

---

## 7. 이번 라운드 (2026-12-20): same-text 3B 스케일업 + open-domain 민감도

| 항목 | 결과 |
|---|---|
| same-text 3B | `Qwen/Qwen2.5-3B-Instruct` (Kaggle T4, 동일 프로토콜·시드·문서 50×16·5개 언어 ko/ar/de/zh/hi): 검증 수용률 1.000(799/800이 1회차), KGW 번역 후 TPR 0.000–0.040(AUC 0.488–0.613), SynthID-Text 동등 수준(0.000–0.060, AUC 0.458–0.544), Truthprint 문서 귀속 0.880–1.000(검증/단일 샘플 동일, 오귀속 0/50), 문장 인증 0.588–0.875. `paper/results/same_text_qwen3b/` |
| 0.5B 진단 | 첫 샘플 313/800 read-back 실패(작은 생성기 drift), 어휘 정규화 probe(canonical/extended)로 KO 0.548→0.731→0.940, AR 0.552→0.637→0.667, DE 0.823→0.850→0.971, ZH/HI 불변. 3B에서도 동일 정규화로 KO 0.632→0.929, AR 0.588→0.686, DE 0.849→0.984. `paper/results/same_text_diagnosis.*` (5개 언어) |
| open-domain 민감도 | leave-one-field-out 25개 변형, 기권/오독 분해(clean 28/120 오독·기권 0; 번역 306/480), 6문장 부분집합 vs 전체 120 비교, 추출기 3개 일치도 0.963–0.972. `paper/results/open_domain_sensitivity.*` |
| 빌드 | `acl_main.pdf` 40쪽, 본문 8쪽 종료, Overfull/미정의 0, `check_submission.py` 통과, 테스트 158 통과·3 skip |

**남은 외부/사람 작업(이번 라운드에서 불가):** ① 사람 패러프레이즈·품질 평가(IRB/주석), ② 공식 SynthID 검출기·SWAN·SemStamp 등 학습 기반 기준선의 동일 텍스트 평가(유료 API/대형 GPU 필요), ③ 7B 이상 생성기 및 열린 도메인 human gold 검증.
