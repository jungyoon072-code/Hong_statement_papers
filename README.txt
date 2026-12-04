진술분석 최신 논문
==================================================

진술 신빙성 평가(CBCA·SVA·Reality Monitoring·Verifiability Approach), 거짓말 탐지, 수사면담, 아동·취약 진술인,
기억·피암시성, 성범죄 진술·허위 신고 분야의 새 논문을 세계 주요 학술지에서 매일 모아 한 화면에 보여 주는 개인용 사이트입니다.

  - 논문 제목, 학술지, 저자(제1저자 소속), 초록, 게재일, 권·호·쪽, 피인용 수를 한눈에 봅니다.
  - 제목과 초록을 한국어로 번역해 보여 줍니다(DeepL 기계 번역, 진술분석 전문용어는 용어집으로 일정하게).
    위쪽 '한글·원문' 단추로 언제든 영어 원문으로 바꿔 볼 수 있습니다.
  - 학술지마다 색인(SSCI 등)과 JIF(2026년 6월 발표 2025년 값)를 함께 보여 줍니다.
  - 초록에서 진술분석 핵심어를 찾아 관련도(핵심·높음·관련)와 주제를 붙이고, 왜 잡혔는지 보여 줍니다.
  - 지난번에 사이트를 본 뒤로 새로 실린 논문에는 빨간 '신규' 도장이 찍힙니다.
  - APA 7판 인용 복사, 무료 원문 바로가기, CSV·RIS(EndNote·Zotero)·BibTeX 내보내기, RSS 를 씁니다.
  - 청년 뉴스·나라장터·공무원 채용 사이트와 같은 방식(GitHub)으로 돌아가며 비용이 들지 않습니다.


■ 선정 학술지 (30곳)
--------------------------------------------------

  JIF = Clarivate Journal Citation Reports 2026년 6월 발표(2025년 JIF). 색인 칸이 '—'인 곳은 확인하지 못한 곳입니다.

  [법심리·수사 전문지]  관련도 3점 이상이면 싣습니다
    The European Journal of Psychology Applied to Legal Context   SSCI  6.6
    Law and Human Behavior                                        SSCI  3.2
    Journal of Applied Research in Memory and Cognition           SSCI  2.4
    Legal and Criminological Psychology                           SSCI  2.0
    Psychology, Crime & Law                                       SSCI  2.0
    Anuario de Psicología Jurídica                                —     2.0
    Behavioral Sciences & the Law                                 SSCI  1.9
    Applied Cognitive Psychology                                  SSCI  1.8
    Psychiatry, Psychology and Law                                SSCI  1.6
    Journal of Police and Criminal Psychology                     ESCI  1.6
    Psychology, Public Policy, and Law                            SSCI  1.5
    Journal of Investigative Psychology and Offender Profiling    —     —

  [아동·폭력 피해 분야]  관련도 5점 이상
    Trauma, Violence, & Abuse                                     SSCI  6.7
    Child Abuse & Neglect                                         SSCI  3.7
    Child Maltreatment                                            SSCI  3.1
    Journal of Interpersonal Violence                             SSCI  2.2
    Journal of Experimental Child Psychology                      SSCI  1.9
    Journal of Child Sexual Abuse                                 SSCI  1.3

  [인접 분야(기억·인지·언어·형사)]  관련도 5점 이상
    Acta Psychologica                                             SSCI  3.8
    Frontiers in Psychology                                       SSCI  3.8
    Cognitive Research: Principles and Implications               SSCI  3.6
    Journal of Language and Social Psychology                     SSCI  2.5
    Journal of Experimental Psychology: Applied                   SSCI  2.3
    Criminal Justice and Behavior                                 SSCI  2.0
    Memory                                                        SSCI  1.9
    Journal of Nonverbal Behavior                                 SSCI  1.9

  [심리학 최상위 종합지]  관련도 5점 이상
    Psychological Bulletin                                        SSCI 19.9
    Psychological Science in the Public Interest                  SSCI 17.6
    Perspectives on Psychological Science                         SSCI  9.5
    Psychological Science                                         SSCI  5.4

  [그 밖의 학술지]
    목록에 없는 학술지(Scientific Reports, PLOS ONE 등)라도 제목에 진술분석 핵심어가 뚜렷하면 따로 모읍니다.

  고른 기준: 진술·증언·면담 연구가 실제로 실리는 곳인지(관련성)를 먼저 보고, 그 안에서 SSCI 색인과 JIF 를 함께 봤습니다.
  JIF 가 낮더라도 수사면담 연구의 주요 통로인 곳(경찰·범죄심리, 수사심리 전문지)은 넣었고, 표시로 구분했습니다.


■ 설치 (처음 한 번, 20분 정도)
--------------------------------------------------

[1단계] GitHub 저장소 만들기

  1. GitHub 오른쪽 위 ＋ → New repository
  2. Repository name: Hong_statement_papers   (이 이름이 사이트 주소에 들어갑니다. 다른 이름이어도 됩니다)
  3. Public 을 고릅니다. (무료 요금제에서 사이트를 열려면 공개 저장소여야 합니다)
  4. 나머지는 그대로 두고 Create repository

[2단계] 파일 올리기

  1. 받은 압축 파일을 풉니다. statement-papers 폴더가 생깁니다.
  2. 새 저장소 화면에서 'uploading an existing file' 링크를 누릅니다.
  3. statement-papers 폴더 '안에 있는 것 전부'(.github, docs, scripts, state, config.json, requirements.txt,
     README.txt, .gitignore)를 끌어다 놓습니다.
     - Mac: .github 폴더는 숨김 폴더라 Finder에서 안 보일 수 있어요. Finder에서 Cmd + Shift + . 을 누르면 보입니다.
  4. Commit changes 를 누릅니다.
  5. 저장소 첫 화면에 .github, docs, scripts, state 폴더가 보이면 성공입니다.

  ※ .github 폴더만 빠졌다면: Actions 탭 → 'set up a workflow yourself' → 파일 이름 main.yml 을 update.yml 로 바꾸고,
     편집 칸의 내용을 지운 뒤 압축 파일 속 .github/workflows/update.yml 내용을 붙여 넣고 Commit changes.

[3단계] 사이트 켜기

  1. 저장소 Settings → Pages
  2. Build and deployment → Source 를 'GitHub Actions' 로 바꿉니다. (따로 저장 버튼은 없습니다)

[4단계] OpenAlex 무료 키 등록 (선택이지만 권장, 3분)

  Elsevier(Child Abuse & Neglect, Acta Psychologica 등)처럼 초록을 공개 목록에 올리지 않는 출판사가 있어서,
  다른 학술 데이터베이스에서 초록을 찾아 채웁니다. OpenAlex 는 2026년 2월부터 무료 키를 받아야 넉넉히 쓸 수 있습니다.
  키가 없어도 사이트는 돌아가지만, 초록이 늦게 채워지거나 빈 논문이 늘어납니다.

  1. https://openalex.org 에 들어가 오른쪽 위에서 가입(무료)합니다. 메일로 온 'Activate your OpenAlex API key' 링크를 누릅니다.
  2. https://openalex.org/settings/api 에서 API key 를 복사합니다.
  3. 저장소 Settings → Secrets and variables → Actions → New repository secret
     Name: OPENALEX_API_KEY / Secret: 복사한 키 → Add secret

  키는 암호화되어 보관되고, 공개 저장소여도 다른 사람에게는 보이지 않습니다.

[5단계] 한글 번역 켜기 (DeepL 무료 키, 5분)

  제목·초록을 한국어로 옮기는 데 DeepL 을 씁니다. 무료 요금제는 한 달 50만 자까지 번역할 수 있고,
  DeepL 안내에 따르면 무료 키는 카드 없이 받을 수 있습니다. 이 단계를 건너뛰면 사이트는 영어 원문으로만 보입니다.

  1. https://www.deepl.com/ko/pro-api 에 들어가 'DeepL API Free'(무료)로 가입합니다.
     - 웹 번역기 구독(DeepL Pro)과 API 는 서로 다른 상품입니다. 꼭 'API' 요금제를 고르세요.
     - 요금제 이름이 'Free'(한 달 50만 자, 매달 다시 채워짐)인지 확인하세요. 혹시 카드 입력 화면이 나오면
       유료 요금제를 고른 것일 수 있으니 뒤로 가서 Free 를 다시 고르세요.
  2. 로그인 → 오른쪽 위 계정 → 'API 키'(API Keys) 탭에서 키를 복사합니다. 무료 요금제 키는 끝이 :fx 입니다.
  3. 저장소 Settings → Secrets and variables → Actions → New repository secret
     Name: DEEPL_API_KEY / Secret: 복사한 키 → Add secret

  한도를 아껴 쓰는 방식
  - 새로 실린 논문을 먼저 번역하고, 처음 훑어 온 지난 논문은 제목을 모두 번역한 뒤 초록을 최신순으로 번역합니다.
  - 한 번 실행에 20만 자까지만 쓰고, 한 달 한도 가운데 6만 자는 그달에 새로 실릴 논문 몫으로 남겨 둡니다.
    그래서 처음 2년치 초록은 한두 달에 걸쳐 차례로 한글이 됩니다(그동안은 영어 초록과 '번역 대기 중'이 보입니다).
  - 한도가 다 차도 돈이 나가지 않고 번역만 멈췄다가, 한도가 다시 채워지면 이어서 번역합니다.

[6단계] 첫 실행

  1. Actions 탭 → 왼쪽 '진술분석 논문 수집·배포'
  2. Run workflow → 실행 방식 '수집' → Run workflow
  3. 첫 실행은 30개 학술지의 최근 24개월치를 모두 훑고 초록을 찾아 채운 뒤 번역까지 하므로 10~30분쯤 걸립니다.
  4. 초록색 체크 표시가 뜨면 사이트가 열립니다.
     사이트 주소: https://jungyoon072-code.github.io/Hong_statement_papers/
     (저장소 이름을 바꿨다면 끝부분을 그 이름으로)

  ※ 파일을 올린 직후에 실행이 한 번 저절로 돌아 빨간 X가 생길 수 있습니다. 3단계 전에 돈 것이라 신경 쓰지 않으셔도 됩니다.

[7단계] 매일 자동 실행 걸기 (cron-job.org, 5분)

  논문은 하루 두 번이면 충분합니다. GitHub 자체 예약(아침·저녁 7시 무렵)도 걸려 있지만 몇 시간씩 늦거나 빠지는 일이 잦아서,
  다른 사이트들처럼 cron-job.org 가 실행 버튼을 대신 누르게 하길 권합니다.

  가. 키 준비 (둘 중 하나)
     ① 새 키 만들기 — 아래 링크를 열면 이름·만료 없음·Actions 읽기·쓰기 권한이 미리 들어가 있습니다.
        https://github.com/settings/personal-access-tokens/new?name=Hong_statement_papers+cron&expires_in=none&actions=write
        Repository access 에서 Only select repositories → Hong_statement_papers 를 고르고 Generate token.
        github_pat_ 로 시작하는 키를 바로 복사해 둡니다. 이 화면을 벗어나면 다시 볼 수 없습니다.
     ② 쓰던 키에 이 저장소 더하기 — https://github.com/settings/personal-access-tokens 에서 공무원 채용용으로 만든 키를 누르고
        Edit → Repository access 에 Hong_statement_papers 를 더하고 Update. 그 키를 그대로 씁니다.

  나. cron-job.org 에 작업 추가 (다른 작업과 같은 방법)
     - Title: 진술분석 논문 수집
     - URL:
         https://api.github.com/repos/jungyoon072-code/Hong_statement_papers/actions/workflows/update.yml/dispatches
     - Execution schedule: Custom → Crontab expression 에 47 6,18 * * *   (매일 아침·저녁 6시 47분, 다른 작업과 겹치지 않게)
     - Save responses in job history: 켜기 / 실행이 실패하면 알림: 켜기
     - Advanced 탭
         Request method: POST
         Headers (5개):
           Authorization          Bearer (가의 키)
           Accept                 application/vnd.github+json
           X-GitHub-Api-Version   2026-03-10
           Content-Type           application/json
           User-Agent             cron-job.org
         Request body: {"ref":"main"}
     - TEST RUN → 200 또는 204 가 나오면 CREATE 로 저장
       (401: Authorization 값 모양 / 403: 키의 Actions 권한 / 404: 주소·저장소 선택 / 422: Request body 를 확인)


■ 화면 쓰는 법
--------------------------------------------------

  - 맨 위: 마지막으로 확인한 시각과 여섯 곳(Crossref·Europe PMC·OpenAlex·Semantic Scholar·Unpaywall·DeepL)의 상태 점.
      초록색 = 정상, 주황색 = 일부 문제(이번엔 건너뜀), 빨간색 = 접속 실패. 점에 마우스를 올리면 이유가 나옵니다.
  - 첫 문장: 지난번 방문 뒤로 새로 실린 논문 수(관련도별). '새 논문만 보기'를 누르면 그것만 남습니다. 다 봤으면 '새 표시 지우기'.
  - 빨간 '신규' 도장: 지난번 방문 뒤로 새로 실린 논문. 20분 안에 다시 열면 도장이 그대로 남아 있습니다.
  - 왼쪽 색 띠와 '핵심·높음·관련': 관련도. 진하면 진술분석과 가까운 논문입니다.
  - 주제 꼬리표: 진술 신빙성 평가 / 거짓말·기만 탐지 / 수사면담 / 아동·취약 진술인 / 기억·피암시성 /
                성범죄 진술·허위 신고 / 언어·자동 분석. 꼬리표를 누르면 그 주제만 남습니다.
  - 초록 속 형광: 노란색 = 강한 핵심어(CBCA, verbal lie detection 등), 파란색 = 약한 핵심어, 초록색 = 찾기 칸에 넣은 낱말.
  - 판별 근거: 이 논문이 왜 잡혔는지(어떤 낱말이 제목·초록 어디에 나왔는지)를 보여 줍니다.
  - 한글·원문: 찾기 칸 옆 단추로 모든 논문을 한글(영어 제목 + 한글 제목 + 한글 초록) 또는 영어 원문으로 봅니다.
    논문마다 '영어로 보기·한글로 보기'로 하나씩 바꿀 수도 있습니다. 고른 방식은 다음에 열 때도 그대로입니다.
    아직 번역되지 않은 초록에는 '한글 번역 대기 중'이 보이고 영어 초록이 나옵니다.
  - 학술지 이름을 누르면 그 학술지 논문만 봅니다. 맨 아래 '선정 학술지 보기'에서 학술지별 색인·JIF·논문 수를 봅니다.
  - 단추
      논문 페이지    DOI 로 출판사 페이지를 엽니다(학교 도서관 접속 상태면 전문을 볼 수 있습니다)
      무료 원문      저자 공개본·개방형 논문이 있을 때만 나옵니다
      영어로 보기    그 논문만 영어 원문 ↔ 한글로 바꿉니다
      APA 인용 복사  APA 7판 참고문헌 한 줄을 복사합니다(워드·한글에 붙이면 학술지명이 기울임체로 들어갑니다)
      파파고 번역    아직 한글 번역이 없는 논문에만 나옵니다. 제목과 초록을 파파고 새 창으로 넘깁니다
                    (번역이 있는 논문은 ⋯ 안에 있습니다. 구글 번역도 ⋯ 안에 있습니다)
      ☆ 관심        관심 논문으로 모아 두고 '관심 논문만'으로 볼 수 있습니다
      읽음 표시      읽은 논문은 흐리게 보이고 '안 읽은 것만'으로 거를 수 있습니다
      ⋯             BibTeX 복사, RIS 파일, 구글 학술검색, PubMed, DOI 복사
  - 거르기: 찾기 칸(제목·초록·저자·학술지, 한글 번역문도 찾음, 단축키 /), 주제, 관련도, 기간, 학술지 묶음, 학술지, 새 논문만, 무료 원문만,
            관심 논문만, 안 읽은 것만. 거른 상태는 주소창에 남으니 즐겨찾기해 두면 같은 조건으로 바로 열립니다.
  - 휴대폰에서는 '조건 더 보기'를 누르면 나머지 거르기가 펼쳐집니다.
  - 맨 아래 내보내기: 지금 화면에 걸러진 논문을 CSV(엑셀, 한글 제목·초록 열 포함)·RIS·BibTeX 로 받거나,
    APA 참고문헌 목록으로 한꺼번에 복사합니다.
    의견서·논문 참고문헌 정리에 쓰시면 됩니다.
  - RSS: 맨 아래 주소를 RSS 앱(Feedly 등)에 넣으면 새 논문을 앱으로 받아 볼 수 있습니다.
  - 관심·읽음 표시는 지금 쓰는 브라우저에만 저장됩니다(휴대폰과 PC가 따로입니다).


■ 실행 방식 (Actions → Run workflow 에서 고름)
--------------------------------------------------

  수집      평소 실행. 학술지마다 지난번 확인한 뒤로 새로 등록된 논문만 봅니다.
  다시훑기  최근 24개월치를 처음부터 다시 판별합니다. 핵심어를 크게 바꿨을 때 씁니다.
            (config.json 의 학술지·핵심어·점수 기준을 고쳐 저장하면 다음 실행 때 자동으로 다시훑기를 합니다)
  연결점검  다섯 출처와 DeepL 에 접속되는지(DeepL 은 이번 달 사용량까지) 확인하고 데이터는 바꾸지 않습니다.
            문제가 생겼을 때 먼저 돌려 보세요.


■ 설정 바꾸기 (config.json)
--------------------------------------------------

  저장소에서 config.json → 연필 단추 → 고친 뒤 Commit changes. 저장하면 수집이 저절로 한 번 돌고, 새 기준으로 다시 판별합니다.
  쉼표(,)와 따옴표(")를 지우거나 남기지 않게 조심하세요. 잘못되면 Actions 기록에 몇째 줄이 틀렸는지 나옵니다.

  - 학술지 더하기: journals 목록에 한 줄을 더합니다. issn 은 학술지 누리집이나 https://portal.issn.org 에서 찾습니다.
      {"id": "영문약칭", "group": "core", "name": "학술지 정식 이름", "issn": ["1234-5678"], "index": "SSCI", "jif": 2.1,
       "publisher": "출판사", "note": "고른 이유"},
    group 은 core(법심리·수사) / child(아동·폭력) / adjacent(인접) / top(최상위) 중 하나.
    새로 더한 학술지는 다음 실행 때 최근 24개월치를 훑습니다.
  - 학술지 빼기: 그 줄을 지웁니다. 그 학술지 논문은 사이트에서 빠집니다
    (단, 제목에 핵심어가 뚜렷한 논문은 '그 밖의 학술지'로 다시 잡힐 수 있습니다).
  - JIF 고치기: 매년 6월 새 JIF 가 나오면 jif 숫자와 jif_label 의 연도를 고칩니다.
  - 핵심어: topics 안의 strong(강한 핵심어, 제목 5점·초록 3점)과 related(약한 핵심어, 제목 2점·초록 1점).
      띄어쓰기와 하이픈은 같게 봅니다            "criteria-based content analysis"
      끝에 * 를 붙이면 뒤에 무엇이 와도 됩니다    "interview*" → interview, interviews, interviewing, interviewer
      전부 대문자 낱말은 대소문자를 구분합니다     "SCAN" (일반 낱말 scan 은 안 잡힘)
      && 는 같은 칸(제목 또는 초록)에 함께 나와야 합니다   "credib* && witness*"
      | 는 그중 하나만 있으면 됩니다            "credib* && rape|sexual assault"
  - 점수 기준: groups 의 min_score. 낮추면 더 많이, 높이면 더 적게 실립니다.
  - 깎는 점수: penalties. 지금은 범인 식별 라인업(lineup) 연구처럼 진술 내용과 먼 주제를 깎아 둡니다.
  - 목록 밖 학술지 검색: broad_search 의 queries. 필요 없으면 "enabled": false.
  - 처음 훑는 기간: backfill_months (24 = 최근 24개월).
  - 번역: translation
      enabled              false 로 바꾸면 번역을 끕니다
      max_chars_per_run    한 번 실행에 쓸 최대 글자 수(20만)
      keep_for_new_papers  한 달 한도 가운데 새 논문 몫으로 남겨 둘 글자 수(6만). 지난 논문 번역은 여기서 멈춥니다
      glossary             전문용어 용어집. "영어 표현": "한국어 번역" 꼴로 더하거나 고칩니다.
                           (예: "forensic interview": "법정면담" 을 "포렌식 면담" 으로 바꾸기)
                           고친 용어집은 그 뒤에 새로 번역하는 글부터 적용됩니다.
  - contact_email: Crossref·Unpaywall 의 이용 규칙에 따라 요청에 붙여 보내는 연락처입니다. 진술분석 홍보용으로 공개하신 주소를
    넣어 두었고, 다른 주소로 바꿔도 됩니다. 공개 저장소라 이 주소는 다른 사람도 볼 수 있습니다.


■ 알아 두실 점
--------------------------------------------------

  - 데이터 출처: 학술지별 새 논문 목록은 Crossref(DOI 등록 기관)에서 가져옵니다. 초록이 Crossref 에 없으면
    Europe PMC → OpenAlex → Semantic Scholar 순서로 찾아 채우고, 무료 원문은 Unpaywall·Europe PMC·OpenAlex 로 확인합니다.
  - 초록을 기다리는 논문: 막 나온 논문은 초록이 어디에도 없을 때가 있습니다. 이런 논문은 최대 3주 동안 기다렸다가
    초록이 나오면 다시 판별하고, 그래도 없으면 제목만으로 판별합니다. 사이트 위쪽에 기다리는 편수가 나옵니다.
  - 게재일: 출판사의 온라인 게재일(없으면 DOI 등록일)입니다. 권·호·쪽이 아직 없으면 '온라인 선공개'로 나오고,
    2주마다 다시 확인해 채웁니다. 피인용 수도 그때 갱신합니다.
  - 한글 제목·초록은 기계 번역입니다. 전문용어는 용어집으로 맞추지만 문장이 어색하거나 뜻이 틀릴 수 있으니,
    의견서·논문에 인용할 때는 반드시 영어 원문을 확인하세요. APA 인용 복사와 내보내기는 원문 제목을 씁니다.
  - 판별은 낱말 기반이라 완벽하지 않습니다. 관련 없는 논문이 자꾸 보이면 그 낱말을 penalties 에 넣고,
    빠지는 논문이 있으면 그 논문 초록의 핵심 표현을 strong/related 에 더하세요.
  - 초록의 저작권은 각 출판사와 저자에게 있습니다. 개인 연구·업무 참고용으로 쓰시고, 사이트 주소는 아는 사람만 볼 수 있지만
    공개 저장소라는 점을 기억해 주세요.
  - 첫 실행 뒤 처음 사이트를 열면 '신규' 도장 없이 시작합니다. 다음 방문부터 그사이 새로 실린 논문에 도장이 찍힙니다.


■ 문제가 생겼을 때
--------------------------------------------------

  - Actions 에 빨간 X: 그 실행을 열고 '논문 수집' 단계를 펼치면 무엇이 안 됐는지 한국어로 적혀 있습니다.
    사이트는 지난번 데이터로 계속 열립니다.
  - Crossref 접속 실패가 계속되면: 잠시 뒤 다시 실행해 보세요. https://status.crossref.org 에서 장애 공지를 볼 수 있습니다.
  - OpenAlex 점이 주황색: 4단계 키를 등록하지 않았거나 하루 사용량을 다 쓴 경우입니다. 키를 넣었는데도 주황이면
    '연결점검'을 돌려 'OPENALEX_API_KEY 값이 맞는지' 문구가 나오는지 보세요(키 앞뒤에 띄어쓰기가 들어가면 안 됩니다).
  - DeepL 점이 주황색: 키가 틀렸거나(무료 키는 끝이 :fx, 앞뒤 띄어쓰기 없이) 이번 달 무료 한도를 다 쓴 경우입니다.
    점에 마우스를 올리면 이유와 이번 달 사용량이 나옵니다. 한도 때문이면 다음 달에 저절로 이어서 번역합니다.
  - Semantic Scholar 점이 주황색: 그 서비스가 바쁠 때 자주 생깁니다. 다음 실행 때 다시 시도하니 그대로 두셔도 됩니다.
  - 사이트가 며칠째 그대로면: 사이트 위쪽에 '마지막 수집이 ○일입니다' 안내가 뜹니다. cron-job.org 작업 기록과 Actions 탭을 확인하세요.
