# REVIEWER_ACCEPT_TODO — ACL/ARR 제출을 위한 P0/P1/P2

> 대상: `paper/main.tex` → `paper/acl_main.tex` (ACL 2027, ARR long paper, anonymous `[review]`).
> 기준 커밋: 이 파일이 추가된 커밋 (아래 "이번 라운드 변경" 참조).
> 원칙: **이 저장소에 커밋된 데이터로 다시 계산·재분석할 수 있는 것은 이 라운드에서 즉시 반영**했고,
> **새 데이터·유료 API·GPU·사람 주석이 필요한 것만 여기에 남겼습니다.** 새 수치를 만들어 넣지 않았습니다.

---

## 0. 현재 상태 요약

| 항목 | 상태 (실측) |
|---|---|
| 본문 8쪽 / 총 페이지 | 28쪽, A4, Times, Type 3 없음, 메타데이터 비어 있음, 초록 198단어 (`check_submission.py` 통과) |
| Limitations / Ethics | 둘 다 존재, 본문은 8쪽에서 종료, Limitations는 9쪽 첫머리 |
| 익명성 | `acl_main.tex`에 저자명·이메일·소속·개인 URL 0건, PDF Author/Title 비어 있음, 아티팩트 zip 식별 문자열 0건 |
| 폭 초과 / 미정의 참조 | Overfull hbox 0건, `??` 0건, `ink_audit` 텍스트 블록 밖 0건 |
| 참고문헌 | 33편, arXiv/Crossref/Anthology 대조 불일치 0건 (`tools/check_refs.py`) |
| 테스트 | `pytest` 118 통과 · 3 skip, `truthprint selftest` 통과 |
| 제목 | **Truthprint: Meaning Entropy, Not Tag Length, Bounds Authenticated Semantic Provenance Under Translation** (2026-12-18 변경; OpenReview 제목도 같이 바꿔야 함) |

**리뷰어 예상 평가(핵심 실험은 그대로; 서사·이론-실험 연결·소거 분석 보강)**

| 축 | 예상 | 근거 |
|---|---|---|
| Soundness | 3 / 4 | 수치가 모두 커밋된 원자료로 재현되고, 게이트·파생 재분석·한계 공개가 촘촘함. 다만 데이터가 닫힌 도메인 합성 템플릿. |
| Excitement | 2 / 4 | 살아남는 메커니즘이 "정보 추출 + HMAC 태그 + 원장"이라 store-and-verify의 구조화 버전으로 읽힘. in-text 워터마크는 음성 결과. |
| Overall | 2.5–3 / 5 | Findings는 가능, main track은 P0 없이는 어려움. |

**예상 거절 사유(심각도 순)** — ①닫힌 도메인 합성 데이터(추출기가 말뭉치 어휘 공유) ②새로움(저장·검색 방어의 구조화 버전) ③기준선 공정성(SynthID 평균 g-값 판정, 0.5B 생성기 1개, SemStamp 자체 재구현) ④재샘플링 의존(1회 샘플 우위는 독일어만) ⑤사람 평가·자유 편집·대규모 공격 부재 ⑥형식 분석이 교과서적.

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

---

## 2. P0 — 이것이 없으면 ①②③④가 그대로 남습니다 (저자 실행 필요)

| # | 항목 | 왜 P0인가 | 완료 기준 | 준비된 것 / 필요한 것 |
|---|---|---|---|---|
| P0-1 🔬 | **열린 도메인 실텍스트 end-to-end** | 거절 사유 ①②의 핵심. 현재 열린 문장 증거는 16문장 파일럿뿐 | 라이선스가 명확한 실제 문장 300+ (예: 뉴스·위키 요약)에 개방 어휘 추출기 적용, 그중 **200+를 사람이 9필드 주석** → 번역 후 문장 TPR·문서 귀속·변조 거부·id-free 오탐 보고 | 노트북 `handoff/Truthprint_W5_NeuralParser_Kaggle.ipynb`(API/CPU), 스키마 `handoff/W5_SCHEMA_KO.md`, 주석 CSV 형식 `handoff/samples/04_human_factuality.csv`. 필요한 것: **무료 API 키**(OpenRouter/Groq/Gemini) + **사람 주석 2인** |
| P0-2 🔬 | **같은 원문 비교의 공정성** | 거절 사유 ③④. 현재 SynthID는 평균 g-값 판정(원문 TPR 0.200), 생성기는 Qwen2.5-0.5B 하나 | (i) 7B급 생성기에서 같은 프로토콜 재실행, (ii) SynthID-Text **학습/Bayesian 판정기**로 원문 TPR을 정상 수준(≥0.9)으로 확보, (iii) 토큰 워터마크에도 같은 재샘플링 예산을 주거나 1회 샘플을 주 결과로 보고 | 노트북 `handoff/Truthprint_W4_Baselines_Kaggle.ipynb` + `handoff/KAGGLE_W4_STEPS_KO.md`, 채점기 `code/scripts/eval_baselines_real.py`. 필요한 것: **GPU(T4/A100)** |
| P0-3 🔬 | **사람의 자유 편집 변조** | "템플릿 재실현 또는 소형 LLM 재작성"이라는 한계가 매 라운드 지적됨 | 사람 2인이 사실 하나를 바꿔 자유롭게 다시 쓴 문장 **200+** → 번역 후 core6/full9 오수락 보고(현재 0.002/0.011과 비교) | 스크립트 `code/scripts/eval_llm_edited_tamper.py --stage score`가 같은 형식의 파일을 그대로 채점. 필요한 것: **사람 편집 200문장** |

---

## 3. P1 — Accept 확률을 실질적으로 올립니다 (실험)

| # | 항목 | 현재 값 | 목표 |
|---|---|---|---|
| P1-1 🔬 | 신경 방어 확대 | GPT-4o-mini N=40, Llama-3.3-70B N=10, 로컬 1.5B N=100(실패) | N≥200, 시드 2개 이상, 7B급 이상 모델, **DIPPER류 패러프레이저** 및 판정기 표적 적대적 패러프레이징 추가 (`code/scripts/eval_neural_defense.py`, 캐시 재채점 가능) |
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
cd code && pip install -e ".[dev]" && pytest -q          # 118 passed, 3 skipped
python3 scripts/eval_scale_model.py                       # paper/results/scale_model.{json,md}
python3 scripts/eval_contract_ablation.py                 # paper/results/contract_ablation.{json,md}
python3 scripts/eval_semantic_fp.py                       # paper/results/semantic_fp.{json,md}
python3 scripts/eval_doc_rule.py                          # paper/results/doc_rule_prediction.{json,md}
python3 scripts/eval_field_errors.py ../paper/results/realmt_b2
cd ../paper && python3 make_acl_source.py && pdflatex acl_main && bibtex acl_main && pdflatex acl_main && pdflatex acl_main
python3 tools/check_submission.py acl_main.pdf && python3 tools/ink_audit.py acl_main.pdf
```
