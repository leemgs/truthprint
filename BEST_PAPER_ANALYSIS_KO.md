# ACL Best Paper 공통점 분석과 Truthprint 격차 (2026-12-19)

> 목적: 최근 ACL Best Paper의 공통점을 찾아 논문에 반영하고, **편집으로 메울 수 있는 격차와 없는 격차를 구분**합니다.
> 원칙: 새 수치를 만들지 않았습니다. 수상작 목록은 아래 공식 페이지에서 직접 읽은 것만 적었습니다.
> 한계: 수상작의 **초록·본문 전체는 읽지 않았습니다.** "공통점"은 제목과 제가 아는 논문 내용에 근거한 **저자(모델)의 질적 해석**이며, 통계적 분석이 아닙니다.

## 1. 확인된 수상작 (공식 페이지에서 직접 확인)

출처: [ACL 2023 Best Papers](https://2023.aclweb.org/program/best_papers/), [ACL 2024 Best Papers](https://2024.aclweb.org/program/best_papers/), [ACL 2025 Awards](https://2025.aclweb.org/program/awards/), [ACL 2026 Best Papers](https://2026.aclweb.org/program/best_papers/)

| 연도 | Best Paper |
|---|---|
| 2023 (3편) | *Do Androids Laugh at Electric Sheep? Humor "Understanding" Benchmarks from The New Yorker Caption Contest*; *What the DAAM: Interpreting Stable Diffusion Using Cross Attention*; *From Pretraining Data to Language Models to Downstream Tasks: Tracking the Trails of Political Biases Leading to Unfair NLP Models* |
| 2024 (7편) | *Mission: Impossible Language Models*; *Semisupervised Neural Proto-Language Reconstruction*; *Why are Sensitive Functions Hard for Transformers?*; *Natural Language Satisfiability: Exploring the Problem Distribution and Evaluating Transformer-based Language Models*; *Deciphering Oracle Bone Language with Diffusion Models*; *Causal Estimation of Memorisation Profiles*; *Aya Model: An Instruction Finetuned Open-Access Multilingual Language Model* |
| 2025 (4편) | *A Theory of Response Sampling in LLMs: Part Descriptive and Part Prescriptive*; *Fairness through Difference Awareness: Measuring Desired Group Discrimination in LLMs*; *Language Models Resist Alignment: Evidence From Data Compression*; *Native Sparse Attention: Hardware-Aligned and Natively Trainable Sparse Attention* |
| 2026 | 페이지 맨 위에 라벨 없이 3편이 나열됨(최우수 논문으로 보이나 **라벨이 없어 확정하지 못함**): *The Imperfective Paradox in Large Language Models*; *Memory Efficiency and Resource-Rational Encoding in Sentence Processing*; *Characterizing the Expressivity of Local Attention in Transformers* |

## 2. 공통점 (질적 해석)

| # | 공통점 | 근거가 되는 수상작 |
|---|---|---|
| C1 | **한 문장으로 말할 수 있는 질문이나 명제**가 제목에 있다 | *Do Androids Laugh…?*, *Why are Sensitive Functions Hard…?*, *Language Models Resist Alignment*, *Fairness through Difference Awareness*, *The Imperfective Paradox in LLMs* |
| C2 | 현상을 보고하는 데서 끝나지 않고 **"왜"를 설명하는 이론·형식 분석**과 통제 실험이 짝을 이룬다 | *Why are Sensitive Functions Hard…?*, *Characterizing the Expressivity of Local Attention*, *A Theory of Response Sampling*, *Language Models Resist Alignment*(압축 관점) |
| C3 | **언어학·인지과학과의 접점**(ACL의 정체성)이 분명하다 | *Imperfective Paradox*, *Resource-Rational Encoding in Sentence Processing*, *Proto-Language Reconstruction*, *Oracle Bone*, *Mission: Impossible Language Models* |
| C4 | **새 평가 렌즈나 측정 틀**을 제시해 다른 연구자가 쓸 수 있다 | *Difference Awareness*(측정), *Tracking the Trails of Political Biases*(파이프라인 추적), *DAAM*(해석 도구) |
| C5 | 실제 모델·실제 데이터·실제 과제에서 보인다. **합성 설정은 통제가 질문의 핵심일 때만** 쓰인다 | *New Yorker Caption Contest*(실제 대회 데이터), *Mission: Impossible*(합성 변형 언어를 쓰지만 통제가 목적) |
| C6 | 결과가 **한 도메인에 갇히지 않고** 일반 현상으로 읽힌다 | 거의 전부 |
| C7 | 사회적·윤리적 함의나 개방 자원이 있는 경우가 많다 | political biases, fairness, Aya, Dolma(다른 상 포함) |

한계 재확인: 위는 11편 이상의 제목과 일반 지식에서 뽑은 경향이며, 예외가 있습니다(예: *Native Sparse Attention*은 대규모 시스템 논문).

## 3. Truthprint의 현재 위치

| 공통점 | 현재 상태 | 근거 |
|---|---|---|
| C1 명제 | ✔ | 제목 "Meaning Entropy, Not Tag Length, Bounds…", 초록 첫 문장이 질문 |
| C2 이론+실험 | △ | Proposition(충돌 하한과 엔트로피 교차)을 실측과 대조(예측 1.1×10⁻⁵, 측정 5.1×10⁻⁶). 다만 증명이 단순 계수 논증이라 "깊은 이론"으로는 읽히지 않을 수 있음 |
| C3 언어학 접점 | △ | 언어별 필드 손실 분류(abstention 대 misread)가 있으나 언어 유형론으로 설명하지는 못함 |
| C4 측정 틀 | ✔ | 계약 엔트로피 렌즈, 필드 소거, 필드별 변조 거부, **이번에 추가한 보고 관행(부록)** |
| C5 실제 데이터 | ✘ | 합성 템플릿 사실문 한 도메인. 추출기가 코퍼스 어휘를 공유함 |
| C6 일반성 | ✘ | 폐쇄 도메인, 소형 생성기 둘, 번역기 하나 |
| C7 윤리·자원 | △ | Ethics 절과 재현 가능한 아티팩트. 공개 자원으로서의 가치는 제한적 |

## 4. 이번에 반영한 것 (새 수치 없음)

- 부록에 **"Reporting practices"** 문단 추가: 계약 엔트로피 명시, id 지정/id 없는 결과 분리 보고, abstention과 misread 분리, 필드별 변조 거부, 평가 데이터로 선택한 값의 명시(C4). 본문 8쪽이 가득 차 있어 본문에는 넣지 못했습니다.
- 앞선 라운드에서 다른 세션이 이미 반영한 것: 명제형 제목과 질문형 초록(C1), Proposition과 실측 대조(C2), 필드 소거(C4), 도메인·모드 범위 명시.

## 5. 편집으로 메울 수 없는 것 (정직한 평가)

**C5와 C6가 가장 큰 격차이며 문장 수정으로는 줄지 않습니다.** 현재 증거로는 Best Paper는 물론 main track Accept도 보장할 수 없습니다. 저의 판단으로는 Best Paper 가능성은 낮습니다. 수상작들은 실제 데이터 위에서 일반적인 통찰을 보였고, 이 논문의 핵심 약점은 정확히 그 반대(합성 단일 도메인)입니다.

저자가 직접 해야 하는 일(우선순위순, 모두 새 데이터 필요):
1. **실제 개방 도메인 텍스트 + 사람 주석 평가** (최소 수백 문서, 개발/테스트 분할을 두고 core6와 임계를 개발 분할에서만 선택): C5, C6 해결의 핵심
2. 번역기를 둘 이상(예: 다른 MT 시스템과 LLM 번역)으로 늘려 번역기 일반성 확인
3. 엔트로피 논지를 실제 문장 분포에서 측정: 실제 텍스트의 계약 충돌 확률 f_C가 얼마인지가 논지의 실질적 가치를 결정
4. 필드 손실을 언어 유형론 특징(pro-drop, 서법 표지, 어순 등)과 연결하는 언어학적 분석: C3
5. 사람의 자유 편집 변조 시험과 사람 품질 평가
