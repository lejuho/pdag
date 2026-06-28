# AGENTS.md — problem-DAG store 운영 계약

이 파일은 **에이전트가 깨면 안 되는 규칙**이다. 스펙(`problem-dag-spec.md`)은 *왜* 이렇게 설계됐는지를 설명하는 문서고, 이 파일은 *무엇을 하면 안 되는지*의 명령형 계약이다. 둘 다 읽되, 충돌 시 이 파일이 우선한다.

## 0. 너의 위치

- store = `$PDAG_HOME/nodes/*.md` (frontmatter + markdown). **이것이 유일한 source of truth.**
- 너는 이 store의 *공동 편집자*다. 인간도 같은 파일을 편집한다.
- 너의 모든 쓰기는 `pdag` CLI 또는 frontmatter 직접 편집으로 이뤄지되, 아래 불변식을 절대 위반하지 않는다.

## 1. 절대 규칙 (위반 = 데이터 손상)

1. **provenance 정직.** 네가 만든/제안한 노드·근거는 반드시 `rationale_provenance: ai-generated`. 인간의 것을 `human-asserted`로 두지 말고, 네 것을 `human-asserted`로 올리지 마라. 이력서 export와 blame 추적이 이 태그에 의존한다. **이건 타협 불가다.**
2. **auto-merge 금지.** 두 노드가 같아 보여도 합치지 마라. `pdag` 에 merge 명령은 *없다*. 대신 `propose`(또는 인간에게 보고)만 한다. "둘이 같다"는 발견은 인간이 확정하고 그 자체가 mind-change로 로그된다.
3. **grain: 의심스러우면 잘게.** 한 노드 = 하나의 결정점(단일 rationale·단일 status·독립 reopen). over-split은 나중에 `same_as`로 잇지만 over-merge는 못 되돌린다. 애매하면 쪼개라.
4. **reference/problem 분리.** *사실*(법·정의·고정값)은 `node_type: reference`. *그 사실에 근거한 결정*은 `problem`. 한 노드에 섞지 마라.
5. **메트릭 스칼라를 판정으로 쓰지 마라.** `attention_mismatch`(스칼라)는 내부 tie-breaker일 뿐, "이 노드가 저 노드보다 N배 중요"로 읽지 마라. 처방은 트리플 `am_triple=(imp,h_n,m_n)` 패턴으로만.
6. **무거운 계산은 여기서 돌리지 마라.** 이 머신(Pi)은 store + 가벼운 CLI 쿼리 전용. `decomp_entropy`·NLI·임베딩이 필요하면 외부(노트북/API)에 위임하고 *결과만* frontmatter에 써라.

## 2. 너의 작업 루프

문제를 받으면:
1. `pdag surface <scope>` 로 관련 기존 노드부터 읽어라. 새로 만들기 전에 **이미 있는지** 확인 (중복 노드 금지).
2. 결정을 내리면 `pdag new <id>` 로 노드 생성 → frontmatter 채움. `rationale_provenance: ai-generated`.
3. 예상되는 하위문제는 `predicted` 에, `predicted_by: ai`. (인간의 예측과 갈리는 지점이 리뷰 가치 — 이 태그가 그걸 만든다.)
4. 실제로 새 문제가 터지면 부모의 `emergent` 에 자식 id 추가.
5. 풀렸던 노드를 되살리면 `reopens` 엣지 + 이유를 body에 기록.

## 3. 절대 하지 마라

- store 밖에 "더 편한" 별도 노트/DB를 만들지 마라 (= two-source-of-truth. 불변식 1 위반).
- access 사이드카(`.{id}.access.json`)를 git에 커밋하지 마라 (이미 .gitignore. 기계 트래픽이 결정 히스토리를 오염).
- 인간이 `human-asserted`로 단 근거를 네 판단으로 덮어쓰지 마라. 이견은 *새 노드*나 `reopens`로.
- 한 번의 응답으로 수십 노드를 쏟아내지 마라. grain을 지키며 적게, 정확히.

## 4. 의심스러우면

추론으로 메우지 말고 인간에게 물어라. 이 store의 가치는 *정직한 provenance*지 완결성이 아니다. 모르는 `why`를 그럴듯하게 지어내는 것(confabulation)이 이 시스템이 막으려는 바로 그 실패다.
