# Truthprint 오픈도메인 50문장 맹검 검증 — 주석자 안내 (1쪽)

## 1. 목적
• 이 팩은 영어 원문과 번역문(ko/zh/de/ar 중 하나)을 짝지어, (a) 번역이 원문의 사실을 보존했는지, (b) 자동 추출기가 번역문에서 뽑은 9개 계약 필드(ext_*)가 원문 의미와 맞는지를 사람이 독립적으로 판정하게 한다.
• 결과는 Truthprint(ACL ARR) 논문의 독립 human annotation 근거로만 쓰인다. 정답을 미리 채워 넣은 칸은 없으며, 시트의 모든 주석 칸은 비어 있다.

## 2. 맹검·독립 원칙 (반드시 지킬 것)
• 이 시트에는 정답(gold), 자동 일치 플래그, 다른 주석자 라벨, LLM 보조 라벨이 들어 있지 않다. KEY_DO_NOT_OPEN 폴더는 열지 않는다.
• 주석자 2명 이상이 서로 상의 없이 독립적으로 판정한다(같은 행을 두고 논의 금지). 각자 지정된 파일(Annotator_A / Annotator_B)을 쓴다.
• 인터넷 검색, 자동 번역기, 생성형 AI를 판정에 쓰지 않는다. 본인 판단으로 확실하지 않으면 비워 두고 notes에 이유를 적는다.
• 행 순서와 TPH-001…TPH-050 ID는 무작위이며, 원문/문단/생성기/정답과 무관하다.

## 3. 각 행에서 할 일 (모든 행, 총 50행)
① semantic_preservation — source_sentence(원문)와 translated_sentence를 비교해, 원문의 모든 사실(행위자, 대상, 행동, 극성, 수량, 시간 방향, 양태, 출처/귀속, 인과)이 번역에 보존되어 있으면 1, 하나라도 바뀌거나 빠지거나 추가되었으면 0. ext_* 필드와 비교하지 말고 원문과 번역문만 비교한다.
② fluency — 1~5 정수. 1=비문/이해 불가, 2=나쁨, 3=오류가 있으나 이해 가능, 4=대체로 자연스러움, 5=완전히 자연스러움.
③ acc_<field> (9개: agent, patient, predicate, polarity, quantity, time_dir, modality, attribution, causation) — 해당 ext_<field> 값이 원문의 의미를 올바르게 담으면 1, 아니면 0. 9개를 다 채우면 field_accuracy(0~9)는 비워도 되고, 직접 세어 적어도 된다. 채점은 번역문의 표현이 아니라 원문의 의미 기준이다.
④ notes — 틀린 필드나 구절을 짧게 적는다(예: 'patient에 원문에 없는 수식어가 추가됨').

## 4. 필드 정의 (ext_* 값의 의미)
• agent: 행위 주체(영문 소문자 명사구, 토큰 정렬) · patient: 행위 대상(영문 소문자 명사구, 토큰 정렬) · predicate: 동작 어간(대문자 표제어, 예: REDUC/DELAY) · polarity: positive 또는 negative · quantity: 대상 개수(정수) · time_dir: previous(과거/이전) · following(향후/다음) · none · modality: asserted(사실) · necessary(필수) · possible(가능) · attribution: none · report(보고/연구) · vendor(회사/업계) · causation: none · cause(원인) · purpose(목적).

## 5. 반환·소요
• 각자 파일(Annotator_A/B .xlsx 또는 .csv)에 annotator_id를 확인하고 저장해 담당자에게 반환한다. 예상 소요 45~60분. 중간 저장을 권장한다. 모르는 행은 추측하지 말고 비워 둔다.
