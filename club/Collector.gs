/*************************************************************
 * 줄넘기 기록 관리 — Jump Earth! 클럽 리그 수집기 (스포츠클럽·태권도장 등)
 * 학교 현황판 수집기와 같은 코드를 새 스프레드시트에 따로 배포함. 나온 주소는 club/national.json 에
 * ------------------------------------------------------------
 * 운영자(선생님) 한 명만 설치합니다. 학교들은 설치할 필요가 없어요.
 *  1) 새 스프레드시트 → 확장 프로그램 → Apps Script → 이 파일 내용 붙여넣기
 *  2) 배포 → 새 배포 → 웹 앱 (실행: 나 / 액세스: 모든 사용자)
 *  3) 나온 …/exec 주소를 저장소의 national.json 의 "collector" 에 넣기
 *
 * 각 학교 화면이 하루 집계(학생별 합계, 이름은 가린 채)를 보내면 여기 쌓이고,
 * 현황판(board.html)·기록실(hall.html)은 여기서 한 달 단위로 묶은 결과를 받아 갑니다.
 *
 * 시트
 *  기록실(hall)은 최근 HALL_MONTHS(12)개 달을 고를 수 있음. Hidden 을 바꾼 뒤 바로 반영하려면 refreshCache 실행
 *
 *  - Schools : PublicId, Name, ShowName, Registered, FirstSeen, LastSeen, Hidden, SchoolName, Teacher, Contact
 *              (Hidden 칸에 1 을 넣으면 그 학교는 현황판·기록실에서 빠집니다)
 *              HideKeys: 학교에서 '보내지 않기'로 고른 학생키 목록 (받지 않고, 받은 것은 지움)
 *              Name 은 현황판에 보이는 이름(공개한 학교만), SchoolName·Teacher·Contact 는 운영자만 보는 칸
 *              (현황판·기록실 응답에는 절대 나가지 않음. 담당 교사·연락처는 관리자 화면에서 보낼 때만 옴)
 *  - Daily   : PublicId, Date, Total, Participants, Camera, Students(JSON), UpdatedAt
 *              Students = [[학생키, 가린이름, 학년, 횟수, 카메라횟수, 최고연속], ...]  (최고연속: 껍데기 5판부터, 스마트 줄넘기·카메라 판정기로 잰 한 번에 이어 뛴 가장 많은 수)
 *  - Duels   : Code, Created, Kind, Dur, Deadline, HostPid, GuestPid, HostRes(JSON), GuestRes(JSON), HostAt, GuestAt  ← 학교 대결(도전장)
 *  - MatDaily: PublicId, Date, Rows(JSON), UpdatedAt   ← 색깔 매트 놀이터(카메라 판정·교사 승인 기록만)
 *              Rows = [[학생키, 가린이름, 학년, 게임, 난이도, 정답착지, 시도, 플레이초, 완주판수, 완주정답, 완주시도], ...]
 *************************************************************/

const COLLECTOR_VERSION = 26;  // 26: 학생별 '보내지 않기' — 고른 학생은 받지 않고, 받은 기록은 모든 달에서 지움  // 25: 실시간 학교 함께 뛰기에 '함께 보스 잡기'·'학교 대항 줄다리기'  // 24: 학생 순위 세 가지 — 많이 뛴 친구(총 횟수) · 100회 넘게 뛴 날 수 · 주 500회 적금(달성한 주 수)  // 23: 학교를 묶을 때 학교 이름 규칙대로 비교 ("전주 전주초등학교" = "전주초등학교", 맨 앞 도 이름은 뗌)  // 22: 꾸준히 뛴 친구 — 평일 5일을 하루 100회 넘게 뛰면 그 주 '달성'(순위가 아니라 달성 여부, 주말은 쉼). 달성한 주 수(wk)·이번 주 뛴 날(tw)·많이 뛴 친구 3명(big). 총 횟수 개인 순위는 학교 안 순위·기록실에서만  // 21: 학교 대결 소식 달별 — ?api=duels&month=YYYY-MM (끝난 달 기준, 달마다 건수), 공개 목록에는 점수를 빼고 날짜만  // 20: 실시간 대결·두 학교 함께 박 깨기·도전장 게시판을 파이어베이스(jumpers-together)로 — 스크립트 속성 FB_URL·FB_SECRET 이 있으면 방 정보와 게시판 변경 신호를 파이어베이스에 써서 두 학교 화면이 바로 바뀜, 없으면 19판처럼  // 19: 도전장 게시판 — 열린 도전장을 올리고 아무 학교나 받기, 실시간 종목은 두 학교 가능 시간이 겹치는 때를 골라 버튼으로 약속 (Posts 시트), 학생 화면용 ?api=posts  // 18: 실시간 학교 함께 뛰기 — 두 학교 선생님 화면이 같은 시각에 시작해 몇 초마다 합계를 주고받음 (실시간 대결 · 두 학교 함께 박 깨기), 자료는 6시간 캐시에만  // 17: 학교 대결 종목 '박 터트리기' — 들어온 학생 수 × 30·50·100회 박을 3분 안에 누가 더 빨리 깨나  // 16: 도전장을 만든 학교는 상대가 받기 전에도 먼저 뛰고 결과를 보낼 수 있음(기록을 걸고 도전)  // 15: 15: 학교 대결(도전장) — Duels 시트, 대결 코드로 두 학교가 같은 종목(점프 Live N분 한 판 / 하루 카메라 기록)을 1인당 평균으로 겨룸  // 14: 학교 이름(운영자 칸 SchoolName)이 같은 시트들(반마다 따로 설치)은 한 학교로 합쳐 집계 — 이름은 "지역 두 글자+학교 이름"(예: 서울햇살초등학교)  // 13: 한 번에 최고 연속 — 학생 줄 6번째 칸(best), 현황판 ropeBest 50등·학교 nb 전국 등수  // 12: 학교 하나 받을 때 학생마다 전국 등수 — 줄넘기 ?api=school (nr 횟수·rr 연속), 색동 ?api=matSchool (nrC 정답 착지·nrT 플레이 시간·nrA 정확도). 50등 밖이어도 전국 몇 등인지  11: 색동 한마당도 같은 순위 방식 — 학교 순위 10등까지(+우리 학교는 ?api=matSchool), 학생 순위 50등까지  10: 현황판 학교 순위는 10등까지만(+우리 학교는 따로), 학교 안 전체 순위는 ?api=school 로 그 학교만  9: 며칠 연속 뛰었나 순위(현황판 streaks, 기록실 streaks3·streaks50)  8: 전국 순위 50등까지(현황판 학생 50명, 기록실 students50·schools50)  7: 매트 '다 함께 하늘까지'(정답 착지 1번 = 1m, 학년도별 누적 climb)  6: 색깔 매트 놀이터 기록(matReport, ?api=matBoard)   4: 학년별 순위(?grade=), 지구 한 바퀴(allTime), 기록실 학생 키(상장용)  5: 지구 한 바퀴 학년도별(3월 1일 시작)
const TZ_ = 'Asia/Seoul';
const STEADY_MIN = 100;   // 하루에 이만큼 넘게 뛰어야 '꾸준히 뛴 날' 하루로 침 (꾸준히 해서 효과가 있을 만한 양)
const SAVE_GOAL = 500;     // 주 500회 적금: 한 주(월~일)에 이만큼 채우면 그 주 달성. 적금 합계는 주마다 여기까지만 쌓임
const STEADY_DAYS = 5;    // 한 주(월~금)에 이만큼의 날을 채우면 그 주 '달성'. 주말은 세지 않음(쉬는 날)
// 'YYYY-MM-DD' 날짜 계산 (시간대와 무관하게 날짜만 다룸)
function ymdAdd_(d, n) { const p = String(d).split('-'); const t = new Date(Date.UTC(+p[0], +p[1] - 1, +p[2] + n)); return t.toISOString().slice(0, 10); }
function ymdDow_(d) { const p = String(d).split('-'); return new Date(Date.UTC(+p[0], +p[1] - 1, +p[2])).getUTCDay(); }   // 0=일 … 6=토
function ymdMonday_(d) { return ymdAdd_(d, -((ymdDow_(d) + 6) % 7)); }
// 그 달에 속한 주(금요일이 그 달에 있는 주)와 이번 주의 평일 날짜 → 그 주 월요일
function steadyWeeks_(month) {
  const map = {}, all = {}, weeks = [], today = today_(), cur = month === month_(today) ? ymdMonday_(today) : '';
  let mon = ymdMonday_(month + '-01');
  for (let i = 0; i < 6; i++, mon = ymdAdd_(mon, 7)) {
    const own = month_(ymdAdd_(mon, 4)) === month;
    if (!own && mon !== cur) continue;
    if (own) weeks.push(mon);
    for (let k = 0; k < 5; k++) map[ymdAdd_(mon, k)] = mon;
    for (let k = 0; k < 7; k++) all[ymdAdd_(mon, k)] = mon;   // 24판: 주 500회 적금은 주말까지 (월~일)
  }
  return { map: map, all: all, weeks: weeks, cur: cur };
}
const SH_SCHOOLS = 'Schools';
const SH_DAILY = 'Daily';
const MAX_STUDENTS_PER_DAY = 1200;
const MAX_COUNT_PER_STUDENT_DAY = 30000;
const MIN_REGISTERED_FOR_RATIO = 5;  // 1인당 평균·참여율 순위는 등록 학생 5명 이상 학교만
const BOARD_CACHE_SEC = 300;
const HALL_MONTHS = 12;          // 기록실에 고를 수 있는 지난 달 수 (시트 자료는 지우지 않음)
const HALL_CACHE_SEC = 21600;    // 끝난 달 기록실 저장 시간(6시간, 최대값). 지난 달은 늦은 입력이 있어 1시간

/************ 입구 ************/
function doGet(e) {
  const q = (e && e.parameter) || {};
  let out;
  try {
    if (q.api === 'board') out = getBoard_(q.month, q.grade);
    else if (q.api === 'school') out = getSchool_(q.pid, q.month, q.grade);
    else if (q.api === 'hall') out = getHall_(q.month);
    else if (q.api === 'matBoard') out = getMatBoard_(q.month, q.game, q.diff, q.band);
    else if (q.api === 'matSchool') out = getMatSchool_(q.pid, q.month, q.game, q.diff, q.band);
    else if (q.api === 'duel') out = duelView_(q.code);
    else if (q.api === 'duels') out = duelList_(q.month);
    else if (q.api === 'posts') out = postsForStudents_(q.pid);
    else out = { collector: COLLECTOR_VERSION, today: today_() };
    out = { ok: true, result: out };
  } catch (err) {
    out = { ok: false, error: String((err && err.message) || err) };
  }
  return json_(out);
}

// 학교 화면에서 오는 보고: {"fn":"report"|"leave","args":[payload]}
function doPost(e) {
  let out;
  try {
    const body = JSON.parse((e && e.postData && e.postData.contents) || '{}');
    const p = (body.args && body.args[0]) || {};
    if (body.fn === 'report') out = report_(p);
    else if (body.fn === 'leave') out = leave_(p);
    else if (body.fn === 'hide') out = hide_(p);
    else if (body.fn === 'matReport') out = matReport_(p);
    else if (body.fn === 'duelCreate') out = duelCreate_(p);
    else if (body.fn === 'duelJoin') out = duelJoin_(p);
    else if (body.fn === 'duelSubmit') out = duelSubmit_(p);
    else if (body.fn === 'duelMine') out = duelMine_(p);
    else if (body.fn === 'duelCancel') out = duelCancel_(p);
    else if (body.fn === 'lmOpen') out = lmOpen_(p);
    else if (body.fn === 'lmJoin') out = lmJoin_(p);
    else if (body.fn === 'lmStart') out = lmStart_(p);
    else if (body.fn === 'lmPush') out = lmPush_(p);
    else if (body.fn === 'lmState') out = lmState_(p);
    else if (body.fn === 'lmLeave') out = lmLeave_(p);
    else if (body.fn === 'lmForPost') out = lmForPost_(p);
    else if (body.fn === 'postCreate') out = postCreate_(p);
    else if (body.fn === 'postList') out = postList_(p);
    else if (body.fn === 'postTake') out = postTake_(p);
    else if (body.fn === 'postReply') out = postReply_(p);
    else if (body.fn === 'postCancel') out = postCancel_(p);
    else throw new Error('알 수 없는 요청');
    out = { ok: true, result: out };
  } catch (err) {
    out = { ok: false, error: String((err && err.message) || err) };
  }
  return json_(out);
}

function json_(o) {
  return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON);
}

/************ 공통 ************/
function today_() { return Utilities.formatDate(new Date(), TZ_, 'yyyy-MM-dd'); }
function month_(d) { return String(d).slice(0, 7); }
function prevMonth_(m) {
  let y = Number(m.slice(0, 4)), mo = Number(m.slice(5, 7)) - 1;
  if (mo === 0) { y--; mo = 12; }
  return y + '-' + (mo < 10 ? '0' : '') + mo;
}
function hex_(s) {
  return Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, String(s), Utilities.Charset.UTF_8)
    .map(function (b) { const v = (b + 256) % 256; return (v < 16 ? '0' : '') + v.toString(16); }).join('');
}
// 학교 비밀키 → 공개 번호 (화면의 natPublicId 와 같은 계산)
function publicId_(key) { return hex_('jr-school|' + key).slice(0, 10); }
// 김하늘 → 김*늘, 이준 → 이*, 남궁민수 → 남**수 (이미 가린 이름이 와도 같은 결과)
function maskName_(n) {
  const c = Array.from(String(n || '').trim());
  if (c.length <= 1) return c.join('');
  if (c.length === 2) return c[0] + '*';
  return c[0] + new Array(c.length - 1).join('*') + c[c.length - 1];
}
function int_(v, max) { const n = Math.round(Number(v)); return (isFinite(n) && n > 0) ? Math.min(n, max) : 0; }
function cleanText_(s, max) { return String(s == null ? '' : s).replace(/[<>\u0000-\u001f]/g, '').trim().slice(0, max); }

function sheet_(name, header) {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sh = ss.getSheetByName(name);
  if (!sh) { sh = ss.insertSheet(name); sh.appendRow(header); }
  return sh;
}
const SCHOOLS_HEADER_ = ['PublicId', 'Name', 'ShowName', 'Registered', 'FirstSeen', 'LastSeen', 'Hidden', 'SchoolName', 'Teacher', 'Contact', 'RegByGrade', 'HideKeys'];
function schoolsSheet_() {
  const sh = sheet_(SH_SCHOOLS, SCHOOLS_HEADER_);
  // 예전(7칸) 시트면 머리줄에 새 칸 이름을 붙인다
  if (sh.getLastColumn() < SCHOOLS_HEADER_.length) sh.getRange(1, 1, 1, SCHOOLS_HEADER_.length).setValues([SCHOOLS_HEADER_]);
  return sh;
}
function dailySheet_() { return sheet_(SH_DAILY, ['PublicId', 'Date', 'Total', 'Participants', 'Camera', 'Students', 'UpdatedAt']); }

/************ 보고 받기 ************/
// p = { key, name, showName, schoolName, teacher?, contact?, registered, registeredByGrade?: {학년: 수}, camPartial, days: [{ date, students: [[sk, name, grade, count, cam], ...] }] }
function report_(p) {
  const key = cleanText_(p.key, 80);
  if (key.length < 16) throw new Error('학교 키가 올바르지 않습니다.');
  const pid = publicId_(key);
  const today = today_();
  const curM = month_(today), prevM = prevMonth_(curM);
  const days = (Array.isArray(p.days) ? p.days : []).slice(0, 70).filter(function (d) {
    const ds = String(d && d.date || '');
    return /^\d{4}-\d{2}-\d{2}$/.test(ds) && ds <= today && (month_(ds) === curM || month_(ds) === prevM);
  });

  let contactSet = false;
  const lock = LockService.getScriptLock();
  lock.waitLock(20000);
  try {
    // 학교 정보
    const ssh = schoolsSheet_();
    const sv = ssh.getDataRange().getValues();
    let srow = -1;
    for (let i = 1; i < sv.length; i++) if (String(sv[i][0]) === pid) { srow = i + 1; break; }
    const showName = !!p.showName;
    const name = showName ? cleanText_(p.name, 40) : '';
    const reg = int_(p.registered, 5000);
    // 학년별 등록 학생 수 (학년별 순위의 1인당 평균·참여율용) — 없으면 비워 둠
    let rbg = '';
    if (p.registeredByGrade && typeof p.registeredByGrade === 'object') {
      const o = {};
      Object.keys(p.registeredByGrade).slice(0, 12).forEach(function (g) { const k = cleanText_(g, 4), n = int_(p.registeredByGrade[g], 5000); if (k && n) o[k] = n; });
      if (Object.keys(o).length) rbg = JSON.stringify(o);
    }
    const schoolName = cleanText_(p.schoolName, 40);
    // 담당 교사·연락처는 관리자 화면에서 보낼 때만 들어온다 (teacher 가 있을 때만 바꿈)
    const teacher = cleanText_(p.teacher, 30);
    const contact = cleanText_(p.contact, 80);
    const now = new Date();
    if (srow === -1) {
      ssh.appendRow([pid, name, showName ? 1 : 0, reg, now, now, '', schoolName, teacher, teacher ? contact : '', rbg]);
      srow = ssh.getLastRow();
    } else {
      ssh.getRange(srow, 2, 1, 3).setValues([[name, showName ? 1 : 0, reg]]);
      ssh.getRange(srow, 6).setValue(now);
      if (schoolName) ssh.getRange(srow, 8).setValue(schoolName);
      if (teacher) ssh.getRange(srow, 9, 1, 2).setValues([[teacher, contact]]);
      if (rbg) ssh.getRange(srow, 11).setValue(rbg);
    }
    contactSet = !!(teacher || (sv[srow - 1] && String(sv[srow - 1][8] || '').trim()));

    // 보내지 않기로 고른 학생 (26판): 새 화면·껍데기는 목록을 함께 보냄. 예전 껍데기가 그대로 보내와도 적어 둔 목록으로 걸러 냄
    const old = hideOf_(ssh, srow), hide = Array.isArray(p.hide) ? hideClean_(p.hide) : old;
    if (JSON.stringify(old) !== JSON.stringify(hide)) hideApply_(pid, ssh, srow, hide);
    const no = {}; hide.forEach(function (k) { no[k] = 1; });

    // 날짜별 집계 (같은 학교·같은 날은 새 값으로 덮어씀)
    const dsh = dailySheet_();
    const dv = dsh.getDataRange().getValues();
    const rowOf = {};
    for (let i = 1; i < dv.length; i++) if (String(dv[i][0]) === pid) rowOf[fmtDate_(dv[i][1])] = i + 1;
    days.forEach(function (d) {
      const prevCam = {}, prevBest = {};
      if (p.camPartial && rowOf[d.date]) {   // 일부만 보내는 예전 보고: 카메라 횟수·최고 연속은 앞서 받은 값을 지킴
        try { JSON.parse(dv[rowOf[d.date] - 1][5] || '[]').forEach(function (s) { prevCam[s[0]] = s[4] || 0; prevBest[s[0]] = s[5] || 0; }); } catch (e) {}
      }
      const seen = {};
      const list = [];
      (Array.isArray(d.students) ? d.students : []).forEach(function (s) {
        if (!Array.isArray(s) || list.length >= MAX_STUDENTS_PER_DAY) return;
        const sk = cleanText_(s[0], 16);
        const c = int_(s[3], MAX_COUNT_PER_STUDENT_DAY);
        if (!sk || !c || seen[sk] || no[sk]) return;
        seen[sk] = 1;
        let cam = Math.min(int_(s[4], MAX_COUNT_PER_STUDENT_DAY), c);
        if (p.camPartial) cam = Math.min(Math.max(cam, prevCam[sk] || 0), c);
        const best = Math.min(Math.max(int_(s[5], MAX_COUNT_PER_STUDENT_DAY), Number(prevBest[sk]) || 0), c);
        list.push(best ? [sk, maskName_(cleanText_(s[1], 20)), cleanText_(s[2], 4), c, cam, best] : [sk, maskName_(cleanText_(s[1], 20)), cleanText_(s[2], 4), c, cam]);
      });
      const total = list.reduce(function (a, s) { return a + s[3]; }, 0);
      const cam = list.reduce(function (a, s) { return a + s[4]; }, 0);
      const row = [pid, d.date, total, list.length, cam, JSON.stringify(list), now];
      if (rowOf[d.date]) dsh.getRange(rowOf[d.date], 1, 1, 7).setValues([row]);
      else if (list.length) { dsh.appendRow(row); rowOf[d.date] = dsh.getLastRow(); }
    });
  } finally {
    lock.releaseLock();
  }
  clearCache_();
  return { publicId: pid, days: days.length, contactSet: contactSet };
}

/************ 학생별 보내지 않기 (26판) ************/
// Schools 시트 HideKeys 칸 = 받지 않을 학생키 목록(JSON). 학생키는 이름·번호로 되돌릴 수 없는 글자
function hideClean_(a) { const o = {}; (Array.isArray(a) ? a : []).slice(0, 2000).forEach(function (k) { k = cleanText_(k, 16); if (/^[0-9a-f]{6,16}$/.test(k)) o[k] = 1; }); return Object.keys(o).sort(); }
function hideOf_(ssh, srow) { try { return hideClean_(JSON.parse(ssh.getRange(srow, 12).getValue() || '[]')); } catch (e) { return []; } }
// 목록을 적고, 그 학생의 줄을 모든 날에서 지운 뒤 그날 합계를 다시 셈. 지운 줄 수를 돌려줌 (잠근 채로 부를 것)
function hideApply_(pid, ssh, srow, hide) {
  ssh.getRange(srow, 12).setValue(hide.length ? JSON.stringify(hide) : '');
  if (!hide.length) return 0;
  const no = {}; hide.forEach(function (k) { no[k] = 1; });
  const dsh = dailySheet_(), dv = dsh.getDataRange().getValues(), now = new Date(); let removed = 0;
  for (let i = 1; i < dv.length; i++) {
    if (String(dv[i][0]) !== pid) continue;
    let list; try { list = JSON.parse(dv[i][5] || '[]'); } catch (e) { continue; }
    const left = list.filter(function (s) { return !no[s[0]]; }); if (left.length === list.length) continue;
    removed += list.length - left.length;
    dsh.getRange(i + 1, 3, 1, 5).setValues([[left.reduce(function (a, s) { return a + s[3]; }, 0), left.length, left.reduce(function (a, s) { return a + (Number(s[4]) || 0); }, 0), JSON.stringify(left), now]]);
  }
  if (removed) hideCache_(pid);
  return removed;
}
// 지난 달 기록실·우리 학교 화면까지 저장본을 지움 → 바로 반영
function hideCache_(pid) {
  refreshCache();
  const info = loadSchools_()[pid], ids = [pid]; if (info && info.canon !== pid) ids.push(info.canon);
  const keys = []; monthsIn_(dailySheet_().getDataRange().getValues()).concat([month_(today_())]).forEach(function (m) { ids.forEach(function (id) { keys.push('school|' + id + '|' + m); GRADES_.forEach(function (g) { keys.push('school|' + id + '|' + m + '|' + g); }); }); });
  CacheService.getScriptCache().removeAll(keys);
}
// 관리자 화면에서 [보내지 않기]를 저장할 때 바로 부름: { key, hide: [학생키…] }
function hide_(p) {
  const key = cleanText_(p.key, 80);
  if (key.length < 16) throw new Error('학교 키가 올바르지 않습니다.');
  const pid = publicId_(key), hide = hideClean_(p.hide), lock = LockService.getScriptLock();
  lock.waitLock(20000);
  try {
    const ssh = schoolsSheet_(), v = ssh.getDataRange().getValues();
    for (let i = 1; i < v.length; i++) if (String(v[i][0]) === pid) { const n = hideApply_(pid, ssh, i + 1, hide); clearCache_(); return { publicId: pid, hidden: hide.length, removed: n }; }
  } finally { lock.releaseLock(); }
  return { publicId: pid, hidden: hide.length, removed: 0 };   // 아직 보낸 적이 없는 학교 (첫 보고 때 목록이 함께 옴)
}

// 참여를 끄면 그 학교 자료를 지운다
function leave_(p) {
  const key = cleanText_(p.key, 80);
  if (key.length < 16) throw new Error('학교 키가 올바르지 않습니다.');
  const pid = publicId_(key);
  const lock = LockService.getScriptLock();
  lock.waitLock(20000);
  let removed = 0;
  try {
    [schoolsSheet_(), dailySheet_(), matSheet_()].forEach(function (sh) {
      const v = sh.getDataRange().getValues();
      for (let i = v.length - 1; i >= 1; i--) if (String(v[i][0]) === pid) { sh.deleteRow(i + 1); removed++; }
    });
  } finally {
    lock.releaseLock();
  }
  clearCache_(); bumpMat_();
  return { publicId: pid, removed: removed };
}

function fmtDate_(v) {
  if (v instanceof Date) return Utilities.formatDate(v, TZ_, 'yyyy-MM-dd');
  return String(v || '').slice(0, 10);
}

/************ 현황판 · 기록실 ************/
function clearCache_() {
  const c = CacheService.getScriptCache();
  const m = month_(today_());
  c.remove('hall|list|' + m); c.remove('hall|' + prevMonth_(m));
  const keys = ['board|' + m, 'board|' + prevMonth_(m), 'alltime'];
  GRADES_.forEach(function (g) { keys.push('board|' + m + '|' + g, 'board|' + prevMonth_(m) + '|' + g); });
  c.removeAll(keys);
}
const GRADES_ = ['1', '2', '3', '4', '5', '6'];

// 학교 이름 맞추기: 띄어쓰기·대소문자 무시, "초등학교"는 "초"로 (서울햇살초등학교 = 서울 햇살초)
// 현황판에 보이는 이름은 정식 명칭으로 통일: 띄어쓰기 빼고, 끝이 "초"·"초교"면 "초등학교", "중"이면 "중학교" (서울 햇살초 → 서울햇살초등학교)
function officialName_(n) { return String(n || '').replace(/\s+/g, '').replace(/초교?$/, '초등학교').replace(/중$/, '중학교'); }
// 23판: 묶을 때는 학교 이름 규칙(schoolname.js)대로 비교 — 맨 앞 도 이름은 떼고, 지역이 겹치면 한 번만
//   "전주 전주초등학교"(시트판) = "전주초등학교"(점퍼스 3) · "전북 무주초등학교" = "무주초등학교"
function schoolKey_(n) {
  let s = officialName_(n);
  const DO = ['경기', '강원', '충북', '충남', '전북', '전남', '경북', '경남', '제주'];
  for (let i = 0; i < DO.length; i++) { const d = DO[i]; if (s.indexOf(d) !== 0 || s.length <= d.length + 3) continue; const rest = s.slice(d.length);
    if (!/^사대부/.test(rest) && !/^(여자)?(초등|중|고등)학교$/.test(rest) && !/^(고성|광주)/.test(rest)) s = rest; break; }
  for (let L = 3; L >= 2; L--) { const r = s.slice(0, L); if (/^[가-힣]+$/.test(r) && s.slice(L).indexOf(r) === 0 && s.length - L >= r.length + 3) { s = s.slice(L); break; } }
  return s.toLowerCase();
}
// 학교 정보. 학교 이름(SchoolName)이 같은 여러 시트(반마다 따로 설치)는 한 학교로 합침:
//  map[각 시트 pid].canon = 대표 pid(먼저 참여한 시트), 대표 정보의 등록 학생 수·학년별 수는 합계
function loadSchools_() {
  const v = schoolsSheet_().getDataRange().getValues();
  const map = {}, groups = {};
  for (let i = 1; i < v.length; i++) {
    const pid = String(v[i][0]);
    if (!pid) continue;
    const named = Number(v[i][2]) === 1 && String(v[i][1]).trim();
    map[pid] = {
      pid: pid, canon: pid,
      label: named ? officialName_(v[i][1]) : '익명 학교 ' + pid.slice(0, 4).toUpperCase(),
      named: !!named,
      registered: Number(v[i][3]) || 0,
      regByGrade: (function () { try { return JSON.parse(v[i][10] || '{}') || {}; } catch (e) { return {}; } })(),
      hidden: String(v[i][6]).trim() === '1',
      first: v[i][4] instanceof Date ? v[i][4].getTime() : i
    };
    const k = schoolKey_(v[i][7]);
    if (k.length >= 3) (groups[k] = groups[k] || []).push(pid);
  }
  Object.keys(groups).forEach(function (k) {
    const ids = groups[k].filter(function (p) { return !map[p].hidden; });
    if (ids.length < 2) return;
    ids.sort(function (a, b) { return map[a].first - map[b].first; });
    const c = map[ids[0]], named = ids.map(function (p) { return map[p]; }).filter(function (x) { return x.named; })[0];
    const merged = Object.assign({}, c, { registered: 0, regByGrade: {}, members: ids });
    if (named) { merged.label = named.label; merged.named = true; }
    ids.forEach(function (p) {
      const x = map[p]; merged.registered += x.registered;
      Object.keys(x.regByGrade || {}).forEach(function (g) { merged.regByGrade[g] = (merged.regByGrade[g] || 0) + (Number(x.regByGrade[g]) || 0); });
      if (p !== c.pid) map[p] = Object.assign({}, x, { canon: c.pid });
    });
    map[c.pid] = merged;
  });
  return map;
}
// 합쳐진 시트의 pid → 대표 pid (현황판·기록실이 "우리 학교"를 찾을 때)
function aliasOf_(schools) { const a = {}; Object.keys(schools).forEach(function (p) { if (schools[p].canon !== p) a[p] = schools[p].canon; }); return a; }

// 한 달치를 학교별·학생별로 묶기
// grade 가 있으면 그 학년 학생만 묶음 (학년별 순위). 1인당 평균·참여율은 학년별 등록 수를 보낸 학교만 순위
function aggregateMonth_(month, schools, dv, grade) {
  const by = {}, SW = steadyWeeks_(month), wd = {}, ws = {};   // ws[학교][학생][주 월요일] = 그 주에 뛴 횟수(월~일) · wd[학교][학생][주 월요일][날짜] = 1 (평일에 STEADY_MIN 넘긴 날)
  for (let i = 1; i < dv.length; i++) {
    const raw = String(dv[i][0]);
    const d = fmtDate_(dv[i][1]);
    const inMonth = month_(d) === month, wkKey = SW.map[d], wkAll = SW.all[d];
    if ((!inMonth && !wkAll) || !schools[raw] || schools[raw].hidden) continue;
    const pid = schools[raw].canon;   // 같은 학교 여러 반 시트는 한 학교로
    let list = [];
    try { list = JSON.parse(dv[i][5] || '[]'); } catch (e) {}
    if (grade) list = list.filter(function (r) { return String(r[2]) === grade; });
    if (!list.length) continue;
    if (wkKey) list.forEach(function (r) {
      if ((Number(r[3]) || 0) < STEADY_MIN) return;
      const a = wd[pid] || (wd[pid] = {}), b = a[r[0]] || (a[r[0]] = {}), c = b[wkKey] || (b[wkKey] = {});
      c[d] = 1;
    });
    if (wkAll) list.forEach(function (r) {
      const n = Number(r[3]) || 0; if (n <= 0) return;
      const a = ws[pid] || (ws[pid] = {}), b = a[r[0]] || (a[r[0]] = {});
      b[wkAll] = (b[wkAll] || 0) + n;
    });
    if (!inMonth) continue;   // 달 밖 날짜(그 주의 앞쪽 평일)는 주 달성 계산에만 씀
    let s = by[pid];
    if (!s) s = by[pid] = { total: 0, camera: 0, days: 0, dset: {}, st: {} };
    if (!s.dset[d]) { s.dset[d] = 1; s.days++; }
    list.forEach(function (r) {
      const c = Number(r[3]) || 0, cam = Number(r[4]) || 0, best = Number(r[5]) || 0;
      s.total += c; s.camera += cam;
      const x = s.st[r[0]] || (s.st[r[0]] = { k: r[0], n: r[1], g: r[2], c: 0, cam: 0, days: 0, best: 0, d100: 0, ds: {} });
      x.n = r[1]; x.g = r[2]; x.c += c; x.cam += cam; x.days++; if (c >= STEADY_MIN) x.d100++; if (c > 0) x.ds[d] = 1; if (best > x.best) x.best = best;
    });
  }
  const list = Object.keys(by).map(function (pid) {
    const s = by[pid], info = schools[pid];
    const students = Object.keys(s.st).map(function (k) { const x = s.st[k], r = run_(x.ds); x.run = r.run; x.runEnd = r.end; delete x.ds;
      const w = (wd[pid] || {})[k] || {};   // 달성한 주 수 · 이번 주에 뛴 평일 수
      x.wk = SW.weeks.filter(function (m) { return Object.keys(w[m] || {}).length >= STEADY_DAYS; }).length;
      x.tw = SW.cur ? Object.keys(w[SW.cur] || {}).length : 0;
      const v = (ws[pid] || {})[k] || {};   // 24판 주 500회 적금: 달성한 주 수 · 적금 합계(주마다 최대 SAVE_GOAL) · 이번 주에 쌓은 횟수
      x.sw = SW.weeks.filter(function (m) { return (v[m] || 0) >= SAVE_GOAL; }).length;
      x.sv = SW.weeks.reduce(function (a, m) { return a + Math.min(v[m] || 0, SAVE_GOAL); }, 0);
      x.now = SW.cur ? (v[SW.cur] || 0) : 0;
      return x; }).sort(function (a, b) { return b.c - a.c; });
    const participants = students.length;
    const gReg = grade ? (Number(info.regByGrade[grade]) || 0) : info.registered;
    const registered = Math.max(gReg, participants);
    return {
      pid: pid, label: info.label, named: info.named,
      total: s.total, camera: s.camera, days: s.days,
      participants: participants, registered: registered,
      avg: registered ? Math.round(s.total / registered) : 0,
      rate: registered ? Math.round(participants / registered * 1000) / 10 : 0,
      ratioOk: registered >= MIN_REGISTERED_FOR_RATIO && (!grade || gReg > 0),
      noReg: !!grade && !gReg,   // 학년별로 볼 때 학년별 학생 수를 안 보낸 학교 (평균·참여율 표시 안 함)
      students: students
    };
  }).filter(function (s) { return s.total > 0; });
  rank_(list, 'total', function () { return true; });
  rank_(list, 'avg', function (s) { return s.ratioOk; });
  rank_(list, 'rate', function (s) { return s.ratioOk; });
  list.sort(function (a, b) { return b.total - a.total; });
  return list;
}
function rank_(list, field, ok) {
  const arr = list.filter(ok).sort(function (a, b) { return b[field] - a[field] || b.total - a.total; });
  list.forEach(function (s) { s.rank = s.rank || {}; s.rank[field] = null; });
  arr.forEach(function (s, i) {
    s.rank[field] = (i > 0 && arr[i - 1][field] === s[field]) ? arr[i - 1].rank[field] : i + 1;
  });
}
function nationalStudents_(schools, n) {
  const all = [];
  schools.forEach(function (s) {
    s.students.forEach(function (x) { all.push({ k: x.k, n: x.n, g: x.g, c: x.c, cam: x.cam, days: x.days, pid: s.pid, school: s.label }); });
  });
  all.sort(function (a, b) { return b.c - a.c; });
  return all.slice(0, n);
}
// 24판: 100회 넘게 뛴 날 수 순위 (같은 날 수면 같은 등수 · 보이는 순서는 총 횟수가 많은 순)
function nationalDays100_(schools, n) {
  const all = [];
  schools.forEach(function (s) { s.students.forEach(function (x) { if (x.d100 > 0) all.push({ n: x.n, g: x.g, d100: x.d100, c: x.c, pid: s.pid, school: s.label }); }); });
  all.sort(function (a, b) { return b.d100 - a.d100 || b.c - a.c; });
  const out = all.slice(0, n);
  out.forEach(function (x, i) { x.rank = (i > 0 && out[i - 1].d100 === x.d100) ? out[i - 1].rank : i + 1; });
  return { list: out, total: all.length };
}
// 24판: 주 500회 적금 순위 — 달성한 주가 많은 순, 같으면 적금 합계(주마다 최대 500)가 많은 순. 둘 다 같으면 같은 등수
function nationalSavings_(schools, n) {
  const all = [];
  schools.forEach(function (s) { s.students.forEach(function (x) { if (x.sv > 0 || x.now > 0) all.push({ n: x.n, g: x.g, sw: x.sw, sv: x.sv, now: x.now, pid: s.pid, school: s.label }); }); });
  all.sort(function (a, b) { return b.sw - a.sw || b.sv - a.sv || b.now - a.now; });
  const out = all.slice(0, n);
  out.forEach(function (x, i) { x.rank = (i > 0 && out[i - 1].sw === x.sw && out[i - 1].sv === x.sv) ? out[i - 1].rank : i + 1; });
  return { list: out, total: all.length };
}
// 꾸준히 뛴 친구: 평일 STEADY_DAYS 일을 하루 STEADY_MIN 회 넘게 뛰면 그 주 달성. 순위가 아니라 달성 여부라 등수를 매기지 않음
// 보여 주는 순서는 달성한 주가 많은 순 → 이번 주 뛴 날이 많은 순 → 이름순 (총 횟수는 순서에도 표시에도 쓰지 않음)
function nationalSteady_(schools, n) {
  const all = [];
  schools.forEach(function (s) {
    s.students.forEach(function (x) { if (x.wk > 0 || x.tw > 0) all.push({ n: x.n, g: x.g, wk: x.wk, tw: x.tw, pid: s.pid, school: s.label }); });
  });
  all.sort(function (a, b) { return b.wk - a.wk || b.tw - a.tw || String(a.n).localeCompare(String(b.n)); });
  return { list: all.slice(0, n), total: all.length,
    week: all.filter(function (x) { return x.tw >= STEADY_DAYS; }).length, month: all.filter(function (x) { return x.wk > 0; }).length };
}
function monthsIn_(dv) {
  const m = {};
  for (let i = 1; i < dv.length; i++) { const d = fmtDate_(dv[i][1]); if (d) m[month_(d)] = 1; }
  return Object.keys(m).sort().reverse();
}

// 그 달에 기록이 있는 학년들 (학년 고르기용)
function gradesIn_(month, dv) {
  const g = {};
  for (let i = 1; i < dv.length; i++) {
    if (month_(fmtDate_(dv[i][1])) !== month) continue;
    try { JSON.parse(dv[i][5] || '[]').forEach(function (r) { if (r[2]) g[String(r[2])] = 1; }); } catch (e) {}
  }
  return Object.keys(g).sort(function (a, b) { return (Number(a) || 99) - (Number(b) || 99) || a.localeCompare(b); });
}
// 학년도: 3월 1일에 시작 (2027-02-28 은 2026학년도)
function schoolYear_(d) { const y = Number(String(d).slice(0, 4)), m = Number(String(d).slice(5, 7)); return String(m >= 3 ? y : y - 1); }
// 지구 한 바퀴: 모든 학교가 뛴 합계 (숨긴 학교 제외). years = 학년도별 합계, year = 지금 학년도
function allTime_(dv, schools) {
  const cache = CacheService.getScriptCache();
  const hit = cache.get('alltime');
  if (hit) return JSON.parse(hit);
  let total = 0, since = '';
  const years = {};
  for (let i = 1; i < dv.length; i++) {
    const pid = String(dv[i][0]);
    if (!schools[pid] || schools[pid].hidden) continue;
    const n = Number(dv[i][2]) || 0;
    total += n;
    const d = fmtDate_(dv[i][1]);
    if (d && (!since || d < since)) since = d;
    if (d) { const sy = schoolYear_(d); years[sy] = (years[sy] || 0) + n; }
  }
  const out = { total: total, since: since, year: schoolYear_(today_()), years: years };
  cache.put('alltime', JSON.stringify(out), 600);
  return out;
}

// 한 달 안에서 하루도 빠지지 않고 이어서 뛴 가장 긴 날 수 (날짜는 그 달 안만 들어옴)
function run_(ds) {
  const days = Object.keys(ds).sort();
  let best = 0, bestEnd = '', cur = 0, prev = 0;
  days.forEach(function (d) {
    const t = Date.UTC(Number(d.slice(0, 4)), Number(d.slice(5, 7)) - 1, Number(d.slice(8, 10))) / 86400000;
    cur = (prev && t - prev === 1) ? cur + 1 : 1; prev = t;
    if (cur >= best) { best = cur; bestEnd = d; }
  });
  return { run: best, end: bestEnd };
}
// 전국 '며칠 연속' 순위: 2일 이상만, 같은 날 수면 같은 등수(뛴 횟수 많은 순으로 보여 줌)
// live: 이번 달이고 어제나 오늘까지 이어지고 있으면 true
function nationalStreaks_(schools, n, live) {
  const all = [], y = live ? Utilities.formatDate(new Date(Date.now() - 86400000), TZ_, 'yyyy-MM-dd') : '';
  schools.forEach(function (s) {
    s.students.forEach(function (x) { if (x.run >= 2) all.push({ n: x.n, g: x.g, run: x.run, c: x.c, pid: s.pid, school: s.label, live: !!(live && x.runEnd >= y) }); });
  });
  all.sort(function (a, b) { return b.run - a.run || b.c - a.c; });
  const out = all.slice(0, n);
  out.forEach(function (x, i) { x.rank = (i > 0 && out[i - 1].run === x.run) ? out[i - 1].rank : i + 1; });
  return out;
}
// 전국 '한 번에 최고 연속' 순위: 스마트 줄넘기·카메라 판정기로 잰 기록(껍데기 5판)만. 같은 수면 같은 등수
function nationalBest_(schools, n) {
  const all = [];
  schools.forEach(function (s) {
    s.students.forEach(function (x) { if (x.best > 0) all.push({ n: x.n, g: x.g, best: x.best, c: x.c, pid: s.pid, school: s.label }); });
  });
  all.sort(function (a, b) { return b.best - a.best || b.c - a.c; });
  const out = all.slice(0, n);
  out.forEach(function (x, i) { x.rank = (i > 0 && out[i - 1].best === x.best) ? out[i - 1].rank : i + 1; });
  return out;
}
function getBoard_(month, grade) {
  const cur = month_(today_());
  month = /^\d{4}-\d{2}$/.test(String(month || '')) ? String(month) : cur;
  grade = cleanText_(grade, 4);
  const ck = 'board|' + month + (grade ? '|' + grade : '');
  const cache = CacheService.getScriptCache();
  const hit = cache.get(ck);
  if (hit) return JSON.parse(hit);
  const dv = dailySheet_().getDataRange().getValues();
  const info = loadSchools_();
  const schools = aggregateMonth_(month, info, dv, grade);
  const steady = nationalSteady_(schools, 50), d100 = nationalDays100_(schools, 50), sav = nationalSavings_(schools, 50);
  const out = {
    month: month, current: cur, updated: new Date().toISOString(),
    grade: grade, grades: gradesIn_(month, dv), allTime: allTime_(dv, info),
    months: monthsIn_(dv),
    minRegistered: MIN_REGISTERED_FOR_RATIO,
    summary: {
      schools: schools.length,
      total: schools.reduce(function (a, s) { return a + s.total; }, 0),
      participants: schools.reduce(function (a, s) { return a + s.participants; }, 0),
      camera: schools.reduce(function (a, s) { return a + s.camera; }, 0)
    },
    students: nationalStudents_(schools, 50),
    steady: steady.list, steadyTotal: steady.total, steadyWeek: steady.week, steadyMonth: steady.month, steadyMin: STEADY_MIN, steadyDays: STEADY_DAYS,
    steadyNow: month === month_(today_()),   // 이번 달을 보고 있을 때만 '이번 주' 칸을 보여 줌
    days100: d100.list, days100Total: d100.total, savings: sav.list, savingsTotal: sav.total, saveGoal: SAVE_GOAL,   // 24판: 학생 순위 세 가지
    big: nationalStudents_(schools, 3),      // 많이 뛴 친구 (총 횟수 상위 3명) — 순위표가 아니라 한 줄로만 알림
    streaks: nationalStreaks_(schools, 50, month === cur),
    ropeBest: nationalBest_(schools, 50),
    alias: aliasOf_(info),
    // 학교 순위는 합계·1인당 평균·참여율 중 하나라도 10등 안인 학교만 (학교가 많아져도 가볍게)
    // 우리 학교 줄과 학교 안 학생 순위는 ?api=school 로 그 학교만 따로 받아 가요
    schoolsTotal: schools.length,
    schools: schools.filter(function (s) { return [s.rank.total, s.rank.avg, s.rank.rate].some(function (r) { return r && r <= BOARD_TOP_SCHOOLS; }); })
      .map(function (s) { return schoolRow_(s); }),
    v: COLLECTOR_VERSION
  };
  const text = JSON.stringify(out);
  if (text.length < 90000) cache.put(ck, text, BOARD_CACHE_SEC);
  return out;
}

const BOARD_TOP_SCHOOLS = 10;
function schoolRow_(s) {
  const o = Object.assign({}, s);
  delete o.students; delete o.ratioOk;
  return o;
}
// 학교 하나: 그 학교 줄(순위 포함) + 학교 안 학생 전체 순위 (이름은 가린 채)
function getSchool_(pid, month, grade) {
  const cur = month_(today_());
  pid = cleanText_(pid, 16);
  month = /^\d{4}-\d{2}$/.test(String(month || '')) ? String(month) : cur;
  grade = cleanText_(grade, 4);
  if (!pid) throw new Error('학교가 없어요');
  { const info = loadSchools_(); if (info[pid]) pid = info[pid].canon; }
  const ck = 'school|' + pid + '|' + month + (grade ? '|' + grade : '');
  const cache = CacheService.getScriptCache();
  const hit = cache.get(ck);
  if (hit) return JSON.parse(hit);
  const schools = aggregateMonth_(month, loadSchools_(), dailySheet_().getDataRange().getValues(), grade);
  const s = schools.filter(function (x) { return x.pid === pid; })[0];
  // 전국 등수: 50등 밖이어도 우리 학교 학생이 전국 몇 등인지 (같은 횟수·같은 날 수면 같은 등수)
  const allC = [], allR = [], allB = [], allD = [], allS = [];
  const sKey = function (y) { return y.sw * 100000 + y.sv; };   // 적금: 달성한 주 수 → 적금 합계
  schools.forEach(function (x) { x.students.forEach(function (y) { allC.push(y.c); if (y.run >= 2) allR.push(y.run); if (y.best > 0) allB.push(y.best); if (y.d100 > 0) allD.push(y.d100); if (y.sv > 0) allS.push(sKey(y)); }); });
  const desc = function (a, b) { return b - a; };
  allC.sort(desc); allR.sort(desc); allB.sort(desc); allD.sort(desc); allS.sort(desc);
  const rankIn = function (arr, v) { let lo = 0, hi = arr.length; while (lo < hi) { const m = (lo + hi) >> 1; if (arr[m] > v) lo = m + 1; else hi = m; } return lo + 1; };
  const out = s ? {
    month: month, grade: grade, schoolsTotal: schools.length, school: schoolRow_(s),
    studentsTotal: allC.length, runTotal: allR.length, bestTotal: allB.length, steadyMin: STEADY_MIN, steadyDays: STEADY_DAYS, saveGoal: SAVE_GOAL, days100Total: allD.length, savingsTotal: allS.length,
    students: s.students.map(function (x) { return { n: x.n, g: x.g, c: x.c, cam: x.cam, days: x.days, wk: x.wk, tw: x.tw, run: x.run, best: x.best, d100: x.d100, sw: x.sw, sv: x.sv, now: x.now, dr: x.d100 > 0 ? rankIn(allD, x.d100) : 0, sr: x.sv > 0 ? rankIn(allS, sKey(x)) : 0, nr: rankIn(allC, x.c), rr: x.run >= 2 ? rankIn(allR, x.run) : 0, nb: x.best > 0 ? rankIn(allB, x.best) : 0 }; })
  } : { month: month, grade: grade, schoolsTotal: schools.length, studentsTotal: allC.length, runTotal: allR.length, bestTotal: allB.length, school: null, students: [] };
  const text = JSON.stringify(out);
  if (text.length < 95000) cache.put(ck, text, BOARD_CACHE_SEC);
  return out;
}

// 지난 달들(이번 달 제외)의 1~3등
// 기록실: 고를 수 있는 달 목록(최근 HALL_MONTHS 개) + 고른 달 하나의 1~3등
// 달마다 따로 계산해서 저장해 두므로 몇 년이 쌓여도 매번 전체를 다시 계산하지 않는다.
// (Schools 시트 Hidden 을 바꾼 뒤 기록실에 바로 반영하려면 편집기에서 refreshCache 실행)
function getHall_(month) {
  const cache = CacheService.getScriptCache();
  const cur = month_(today_());
  let dv = null;
  const rows = function () { return dv || (dv = dailySheet_().getDataRange().getValues()); };
  let list = null;
  const hitL = cache.get('hall|list|' + cur);
  if (hitL) list = JSON.parse(hitL);
  else {
    list = monthsIn_(rows()).filter(function (m) { return m < cur; }).slice(0, HALL_MONTHS);
    cache.put('hall|list|' + cur, JSON.stringify(list), 3600);
  }
  const want = list.indexOf(String(month || '')) >= 0 ? String(month) : (list[0] || '');
  let detail = null;
  if (want) {
    const hit = cache.get('hall10|' + want);
    if (hit) detail = JSON.parse(hit);
    else {
      detail = hallMonth_(want, loadSchools_(), rows());
      const text = JSON.stringify(detail);
      if (text.length < 95000) cache.put('hall10|' + want, text, want === prevMonth_(cur) ? 3600 : HALL_CACHE_SEC);
    }
  }
  return { current: cur, updated: new Date().toISOString(), minRegistered: MIN_REGISTERED_FOR_RATIO, list: list, month: detail, alias: aliasOf_(loadSchools_()) };
}

function hallMonth_(m, schoolsInfo, dv) {
  const top3 = function (list, field) {
    return list.filter(function (s) { return s.rank[field] && s.rank[field] <= 3; })
      .sort(function (a, b) { return a.rank[field] - b.rank[field]; })
      .map(function (s) { return { rank: s.rank[field], label: s.label, named: s.named, pid: s.pid, total: s.total, avg: s.avg, rate: s.rate, participants: s.participants, registered: s.registered, camera: s.camera }; });
  };
  const schools = aggregateMonth_(m, schoolsInfo, dv);
  const studs = nationalStudents_(schools, 50);
  const st3 = [], st50 = [];
  let r = 0;
  studs.forEach(function (x, i) {
    r = (i > 0 && studs[i - 1].c === x.c) ? r : i + 1;
    if (r <= 3) st3.push({ rank: r, k: x.k, pid: x.pid, n: x.n, g: x.g, c: x.c, cam: x.cam, school: x.school });
    st50.push({ rank: r, pid: x.pid, n: x.n, g: x.g, c: x.c, cam: x.cam, school: x.school });
  });
  // 50등까지 (기록실 팝업용)
  const top50 = function (list, field) {
    return list.filter(function (s) { return s.rank[field]; })
      .sort(function (a, b) { return a.rank[field] - b.rank[field]; }).slice(0, 50)
      .map(function (s) { return { rank: s.rank[field], label: s.label, named: s.named, pid: s.pid, total: s.total, avg: s.avg, rate: s.rate }; });
  };
  return {
    month: m,
    schoolCount: schools.length,
    total: schools.reduce(function (a, s) { return a + s.total; }, 0),
    schools: { total: top3(schools, 'total'), avg: top3(schools, 'avg'), rate: top3(schools, 'rate') },
    students: st3,
    students50: st50,
    streaks50: (function () { return nationalStreaks_(schools, 50, false).map(function (x) { delete x.live; return x; }); })(),
    best50: nationalBest_(schools, 50),   // 13판: 한 번에 최고 연속
    days50: nationalDays100_(schools, 50).list, savings50: nationalSavings_(schools, 50).list.map(function (x) { delete x.now; return x; }), saveGoal: SAVE_GOAL,   // 24판
    schools50: { total: top50(schools, 'total'), avg: top50(schools, 'avg'), rate: top50(schools, 'rate') },
    // 학교별 학생 1~3등 (학교 안 순위)
    inSchool: schools.slice(0, 30).map(function (s) {
      return { label: s.label, named: s.named, pid: s.pid, top: s.students.slice(0, 3).map(function (x) { return { k: x.k, n: x.n, g: x.g, c: x.c }; }) };
    })
  };
}

// 운영자용: 현황판·기록실 저장본을 모두 지움 (Hidden 을 바꾼 뒤 바로 반영하고 싶을 때 편집기에서 실행)
function refreshCache() {
  const c = CacheService.getScriptCache();
  const months = monthsIn_(dailySheet_().getDataRange().getValues());
  const cur = month_(today_());
  const keys = ['hall|list|' + cur, 'board|' + cur, 'alltime'];
  months.forEach(function (m) { keys.push('hall|' + m, 'hall8|' + m, 'hall9|' + m, 'hall10|' + m, 'board|' + m); GRADES_.forEach(function (g) { keys.push('board|' + m + '|' + g); }); });
  c.removeAll(keys);
  return keys.length;
}

/************ 색깔 매트 놀이터 (카메라 판정 기록) ************/
// 학교(Schools 시트)는 줄넘기와 함께 씀: 같은 학교 키면 같은 학교.
// 학교 쪽에서 카메라 판정 + 교사 승인된 기록만 하루 단위로 묶어 보냄. 같은 학교·같은 날은 새 값으로 덮어씀.
const SH_MAT = 'MatDaily';
const MAT_GAMES_ = ['basic', 'stroop', 'memory', 'rhythm', 'dir', 'quiz', 'assoc', 'twist', 'freeze', 'lava'];
const MAT_MAX_ROWS_PER_DAY = 3000;
const MAT_MAX_ATTEMPTS_DAY = 5000;      // 한 학생·한 게임·한 난이도 하루 시도 상한
const MAT_MAX_SEC_DAY = 2 * 3600;     // 하루 2시간까지만 인정
const MAT_BANDS_ = { '1-2': ['1', '2'], '3-4': ['3', '4'], '5-6': ['5', '6'] };
const MAT_TOP_ = 50;   // 매트 학생 순위 50등까지 (현황판은 10등, 나머지는 팝업)

function matSheet_() { return sheet_(SH_MAT, ['PublicId', 'Date', 'Rows', 'UpdatedAt']); }
function matVer_() { return CacheService.getScriptCache().get('matver') || '0'; }
function bumpMat_() { CacheService.getScriptCache().put('matver', String(Date.now()), 21600); }
function bandOf_(g) { g = String(g); for (const b in MAT_BANDS_) if (MAT_BANDS_[b].indexOf(g) >= 0) return b; return ''; }

// p = { key, name, showName, schoolName, days: [{ date, rows: [[sk, name, grade, game, diff, correct, attempts, playSec, doneRuns, doneCorrect, doneAttempts], ...] }] }
function matReport_(p) {
  const key = cleanText_(p.key, 80);
  if (key.length < 16) throw new Error('학교 키가 올바르지 않습니다.');
  const pid = publicId_(key);
  const today = today_();
  const curM = month_(today), prevM = prevMonth_(curM);
  const days = (Array.isArray(p.days) ? p.days : []).slice(0, 70).filter(function (d) {
    const ds = String(d && d.date || '');
    return /^\d{4}-\d{2}-\d{2}$/.test(ds) && ds <= today && (month_(ds) === curM || month_(ds) === prevM);
  });
  let saved = 0;
  const lock = LockService.getScriptLock();
  lock.waitLock(20000);
  try {
    // 학교 정보: 없으면 만들고, 있으면 마지막 보고 시각·공개 이름만 고침 (줄넘기 쪽 칸은 건드리지 않음)
    const ssh = schoolsSheet_();
    const sv = ssh.getDataRange().getValues();
    let srow = -1;
    for (let i = 1; i < sv.length; i++) if (String(sv[i][0]) === pid) { srow = i + 1; break; }
    const showName = !!p.showName;
    const name = showName ? cleanText_(p.name, 40) : '';
    const schoolName = cleanText_(p.schoolName, 40);
    const now = new Date();
    if (srow === -1) ssh.appendRow([pid, name, showName ? 1 : 0, 0, now, now, '', schoolName, '', '', '']);
    else {
      ssh.getRange(srow, 2, 1, 2).setValues([[name, showName ? 1 : 0]]);
      ssh.getRange(srow, 6).setValue(now);
      if (schoolName) ssh.getRange(srow, 8).setValue(schoolName);
    }

    const msh = matSheet_();
    const mv = msh.getDataRange().getValues();
    const rowOf = {};
    for (let i = 1; i < mv.length; i++) if (String(mv[i][0]) === pid) rowOf[fmtDate_(mv[i][1])] = i + 1;
    days.forEach(function (d) {
      const seen = {};
      const list = [];
      (Array.isArray(d.rows) ? d.rows : []).forEach(function (r) {
        if (!Array.isArray(r) || list.length >= MAT_MAX_ROWS_PER_DAY) return;
        const sk = cleanText_(r[0], 16);
        const game = cleanText_(r[3], 12);
        const diff = cleanText_(r[4], 12);
        if (!sk || MAT_GAMES_.indexOf(game) < 0 || !diff) return;
        const id = sk + '|' + game + '|' + diff;
        if (seen[id]) return;
        const attempts = int_(r[6], MAT_MAX_ATTEMPTS_DAY);
        const correct = Math.min(int_(r[5], MAT_MAX_ATTEMPTS_DAY), attempts);
        const sec = int_(r[7], MAT_MAX_SEC_DAY);
        if (!attempts && !sec) return;
        const doneRuns = int_(r[8], 200);
        const doneAttempts = doneRuns ? Math.min(int_(r[10], MAT_MAX_ATTEMPTS_DAY), attempts) : 0;
        const doneCorrect = doneRuns ? Math.min(int_(r[9], MAT_MAX_ATTEMPTS_DAY), doneAttempts, correct) : 0;
        seen[id] = 1;
        list.push([sk, maskName_(cleanText_(r[1], 20)), cleanText_(r[2], 4), game, diff, correct, attempts, sec, doneAttempts ? doneRuns : 0, doneCorrect, doneAttempts]);
      });
      const row = [pid, d.date, JSON.stringify(list), now];
      if (rowOf[d.date]) msh.getRange(rowOf[d.date], 1, 1, 4).setValues([row]);
      else if (list.length) { msh.appendRow(row); rowOf[d.date] = msh.getLastRow(); }
      saved += list.length;
    });
  } finally {
    lock.releaseLock();
  }
  clearCache_(); bumpMat_();
  return { publicId: pid, days: days.length, rows: saved };
}

// ?api=matBoard&month=YYYY-MM&game=stroop&diff=normal&band=3-4
// 학생 순위 셋(누적 정답 착지 · 누적 플레이 시간 · 정확도[완주한 판만]) + 학교 순위(정답 착지 합)
// 매트 기록 모으기 (현황판·학교 하나가 함께 씀): 고른 달·게임·난이도·학년군
function matAggregate_(month, game, diff, band) {
  const schools = loadSchools_();
  const mv = matSheet_().getDataRange().getValues();
  const st = {}, sc = {}, months = {}, diffs = {}, games = {};
  const climbYears = {}; let climbSince = '';   // 다 함께 하늘까지: 모든 게임·난이도·학년의 정답 착지 합 (학년도별)
  for (let i = 1; i < mv.length; i++) {
    const pid = String(mv[i][0]);
    const d = fmtDate_(mv[i][1]);
    if (!schools[pid] || schools[pid].hidden) continue;
    if (d) months[month_(d)] = 1;
    let rows = [];
    try { rows = JSON.parse(mv[i][2] || '[]'); } catch (e) {}
    if (d) {
      const sy = schoolYear_(d);
      rows.forEach(function (r) { climbYears[sy] = (climbYears[sy] || 0) + (Number(r[5]) || 0); });
      if (rows.length && (!climbSince || d < climbSince)) climbSince = d;
    }
    if (month_(d) !== month) continue;
    rows.forEach(function (r) {
      games[r[3]] = 1;
      if (r[3] !== game) return;
      diffs[r[4]] = 1;
      if (diff && r[4] !== diff) return;
      if (band && bandOf_(r[2]) !== band) return;
      const k = pid + '|' + r[0];
      const x = st[k] || (st[k] = { k: r[0], pid: pid, school: schools[pid].label, n: r[1], g: r[2], correct: 0, attempts: 0, sec: 0, runs: 0, dc: 0, da: 0 });
      x.n = r[1]; x.g = r[2];
      x.correct += Number(r[5]) || 0; x.attempts += Number(r[6]) || 0; x.sec += Number(r[7]) || 0;
      x.runs += Number(r[8]) || 0; x.dc += Number(r[9]) || 0; x.da += Number(r[10]) || 0;
      const s = sc[pid] || (sc[pid] = { pid: pid, label: schools[pid].label, named: schools[pid].named, correct: 0, sec: 0, students: {} });
      s.correct += Number(r[5]) || 0; s.sec += Number(r[7]) || 0; s.students[r[0]] = 1;
    });
  }
  const all = Object.keys(st).map(function (k) { const x = st[k]; x.acc = x.da ? Math.round(x.dc / x.da * 1000) / 10 : null; return x; });
  const schoolList = Object.keys(sc).map(function (p) { const s = sc[p]; return { pid: s.pid, label: s.label, named: s.named, correct: s.correct, sec: s.sec, participants: Object.keys(s.students).length }; })
    .sort(function (a, b) { return b.correct - a.correct || b.sec - a.sec; });
  let r = 0;
  schoolList.forEach(function (s, i) { r = (i > 0 && schoolList[i - 1].correct === s.correct) ? r : i + 1; s.rank = r; });
  return { all: all, schoolList: schoolList, months: months, diffs: diffs, games: games, climbYears: climbYears, climbSince: climbSince };
}
const matPub_ = function (x) { return { n: x.n, g: x.g, pid: x.pid, school: x.school, correct: x.correct, attempts: x.attempts, sec: x.sec, runs: x.runs, acc: x.acc }; };
function matRanked_(arr, val, top) {
  let r = 0;
  return arr.slice(0, top).map(function (x, i) { r = (i > 0 && val(arr[i - 1]) === val(x)) ? r : i + 1; const o = matPub_(x); o.rank = r; return o; });
}
const MAT_TOP_SCHOOLS_ = 10;

function getMatBoard_(month, game, diff, band) {
  const cur = month_(today_());
  month = /^\d{4}-\d{2}$/.test(String(month || '')) ? String(month) : cur;
  game = MAT_GAMES_.indexOf(String(game)) >= 0 ? String(game) : 'stroop';
  diff = cleanText_(diff, 12);
  band = MAT_BANDS_[band] ? String(band) : '';
  const cache = CacheService.getScriptCache();
  const ck = 'mat|' + matVer_() + '|' + month + '|' + game + '|' + diff + '|' + band;
  const hit = cache.get(ck);
  if (hit) return JSON.parse(hit);

  const A = matAggregate_(month, game, diff, band), all = A.all;
  const byCorrect = all.filter(function (x) { return x.correct > 0; }).sort(function (a, b) { return b.correct - a.correct || b.sec - a.sec; });
  const byTime = all.filter(function (x) { return x.sec > 0; }).sort(function (a, b) { return b.sec - a.sec || b.correct - a.correct; });
  const byAcc = all.filter(function (x) { return x.runs > 0 && x.da > 0; }).sort(function (a, b) { return b.acc - a.acc || b.dc - a.dc; });

  const out = {
    month: month, current: cur, updated: new Date().toISOString(),
    game: game, diff: diff, band: band,
    months: Object.keys(A.months).sort().reverse(),
    games: Object.keys(A.games), diffs: Object.keys(A.diffs),
    climb: { year: schoolYear_(today_()), years: A.climbYears, since: A.climbSince, unitM: 1 },
    summary: { schools: A.schoolList.length, students: all.length, correct: all.reduce(function (a, x) { return a + x.correct; }, 0), sec: all.reduce(function (a, x) { return a + x.sec; }, 0) },
    correct: matRanked_(byCorrect, function (x) { return x.correct; }, MAT_TOP_),
    time: matRanked_(byTime, function (x) { return x.sec; }, MAT_TOP_),
    accuracy: matRanked_(byAcc, function (x) { return x.acc; }, MAT_TOP_),
    // 학교 순위는 10등까지만 (우리 학교 줄과 학교 안 순위는 ?api=matSchool 로 그 학교만)
    schoolsTotal: A.schoolList.length,
    schools: A.schoolList.slice(0, MAT_TOP_SCHOOLS_),
    v: COLLECTOR_VERSION
  };
  const text = JSON.stringify(out);
  if (text.length < 90000) cache.put(ck, text, BOARD_CACHE_SEC);
  return out;
}

// ?api=matSchool&pid=…&month=…&game=…&diff=…&band=… : 학교 하나의 줄(순위 포함) + 학교 안 학생 전체 순위(정답 착지 순, 이름은 가린 채)
function getMatSchool_(pid, month, game, diff, band) {
  const cur = month_(today_());
  pid = cleanText_(pid, 16);
  month = /^\d{4}-\d{2}$/.test(String(month || '')) ? String(month) : cur;
  game = MAT_GAMES_.indexOf(String(game)) >= 0 ? String(game) : 'stroop';
  diff = cleanText_(diff, 12);
  band = MAT_BANDS_[band] ? String(band) : '';
  if (!pid) throw new Error('학교가 없어요');
  const cache = CacheService.getScriptCache();
  const ck = 'matsc|' + matVer_() + '|' + pid + '|' + month + '|' + game + '|' + diff + '|' + band;
  const hit = cache.get(ck);
  if (hit) return JSON.parse(hit);
  const A = matAggregate_(month, game, diff, band);
  const school = A.schoolList.filter(function (s) { return s.pid === pid; })[0] || null;
  const mine = A.all.filter(function (x) { return x.pid === pid && (x.correct > 0 || x.sec > 0); })
    .sort(function (a, b) { return b.correct - a.correct || b.sec - a.sec; });
  // 전국 등수: 현황판 세 순위(정답 착지·플레이 시간·정확도)와 같은 기준, 같은 값이면 같은 등수 (해당 없으면 0)
  const desc = function (a, b) { return b - a; };
  const vC = [], vT = [], vA = [];
  A.all.forEach(function (x) { if (x.correct > 0) vC.push(x.correct); if (x.sec > 0) vT.push(x.sec); if (x.runs > 0 && x.da > 0) vA.push(x.acc); });
  vC.sort(desc); vT.sort(desc); vA.sort(desc);
  const rankIn = function (arr, v) { let lo = 0, hi = arr.length; while (lo < hi) { const m = (lo + hi) >> 1; if (arr[m] > v) lo = m + 1; else hi = m; } return lo + 1; };
  const out = { month: month, game: game, diff: diff, band: band, schoolsTotal: A.schoolList.length, school: school,
    correctTotal: vC.length, timeTotal: vT.length, accTotal: vA.length,
    students: matRanked_(mine, function (x) { return x.correct; }, 500).map(function (o, i) {
      const x = mine[i];
      o.nrC = x.correct > 0 ? rankIn(vC, x.correct) : 0;
      o.nrT = x.sec > 0 ? rankIn(vT, x.sec) : 0;
      o.nrA = (x.runs > 0 && x.da > 0) ? rankIn(vA, x.acc) : 0;
      delete o.pid; delete o.school; return o;
    }) };
  const text = JSON.stringify(out);
  if (text.length < 95000) cache.put(ck, text, BOARD_CACHE_SEC);
  return out;
}


/************ 학교 대결 (도전장) — 15판 ************
 * 한 학교가 종목을 정해 도전장(대결 코드 6자리)을 만들고, 상대 학교 선생님이 코드를 넣어 받아들임.
 * 종목  run : 점프 Live 에서 dur 초(60·120·180) 한 판 — 선생님 화면이 그 판 결과(합계·뛴 학생 수)를 보냄
 *       day : 기한 안의 하루를 골라 그날 카메라로 인증된 횟수 — 수집기에 이미 모인 하루 집계(Daily)로 계산
 *       bak : 박 터트리기 — 들어온 학생 수 × dur(30·50·100)회 박을 3분 안에 깨는 시간 (17판, dur 칸에 1인당 횟수)
 * 겨루는 값: run = 합계 ÷ 뛴 학생 수, day = 카메라 횟수 ÷ 등록 학생 수, bak = 깬 시간(짧을수록) · 못 깨면 몇 % 채웠나
 * 반마다 따로 설치해 합친 학교는 대표 학교(canon)로 묶음 */
const SH_DUELS = 'Duels';
const DUEL_HEADER_ = ['Code', 'Created', 'Kind', 'Dur', 'Deadline', 'HostPid', 'GuestPid', 'HostRes', 'GuestRes', 'HostAt', 'GuestAt'];
const DUEL_CH_ = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
function duelsSheet_() { return sheet_(SH_DUELS, DUEL_HEADER_); }
function duelSide_(key, schools) {
  const k = cleanText_(key, 80);
  if (k.length < 16) throw new Error('학교 키가 올바르지 않습니다. 전국 현황판 참여를 먼저 켜 주세요.');
  const pid = publicId_(k), s = schools[pid];
  if (!s) throw new Error('아직 전국 현황판에 한 번도 보고되지 않은 학교예요. 기록을 하나 넣은 뒤 다시 해 주세요.');
  if (s.hidden) throw new Error('현황판에서 빠진 학교라 대결을 할 수 없어요.');
  return s.canon;
}
function duelRead_(sh) {
  const v = sh.getDataRange().getValues(), out = [];
  for (let i = 1; i < v.length; i++) {
    const r = v[i]; if (!r[0]) continue;
    const j = function (x) { try { return x ? JSON.parse(x) : null; } catch (e) { return null; } };
    const d = function (x) { return x instanceof Date ? Utilities.formatDate(x, TZ_, 'yyyy-MM-dd') : String(x || ''); };
    out.push({ row: i + 1, code: String(r[0]), created: d(r[1]), kind: String(r[2]), dur: Number(r[3]) || 0, deadline: d(r[4]),
      host: String(r[5]), guest: String(r[6] || ''), hostRes: j(r[7]), guestRes: j(r[8]) });
  }
  return out;
}
function duelPublic_(x, schools) {
  const side = function (pid, res) { if (!pid) return null; const s = schools[pid] || {}; return { pid: pid, label: s.label || '익명 학교', named: !!s.named, res: res || null }; };
  const today = today_(), h = side(x.host, x.hostRes), g = side(x.guest, x.guestRes);
  const done = !!(x.hostRes && x.guestRes), expired = !done && today > x.deadline;
  let winner = '';
  if (done && x.kind === 'bak') {
    const A = x.hostRes, B = x.guestRes;
    if (A.ok && B.ok) winner = A.sec < B.sec ? 'host' : B.sec < A.sec ? 'guest' : 'tie';
    else if (A.ok !== B.ok) winner = A.ok ? 'host' : 'guest';
    else winner = A.pct > B.pct ? 'host' : B.pct > A.pct ? 'guest' : 'tie';
  } else if (done) { const a = Number(x.hostRes.avg) || 0, b = Number(x.guestRes.avg) || 0; winner = a > b ? 'host' : b > a ? 'guest' : 'tie'; }
  const end = done ? [x.hostRes.at || '', x.guestRes.at || ''].sort().pop() || x.created : '';   // 두 학교가 모두 결과를 보낸 날 (21판)
  return { code: x.code, kind: x.kind, dur: x.dur, created: x.created, deadline: x.deadline, end: end, host: h, guest: g,
    status: done ? 'done' : expired ? 'expired' : !x.guest ? 'waiting' : 'playing', winner: winner };
}
// 현황판(누구나 보는 곳)용: 점수·승패를 빼고 두 학교·종목·날짜만 (결과는 두 학교 관리자 메뉴에서만)
function duelNews_(x, schools) {
  const o = duelPublic_(x, schools), side = function (s) { return s ? { pid: s.pid, label: s.label, named: s.named } : null; };
  return { code: o.code, kind: o.kind, dur: o.dur, created: o.created, end: o.end, mon: (o.end || o.created).slice(0, 7), host: side(o.host), guest: side(o.guest), status: o.status };
}
function duelCreate_(p) {
  const schools = loadSchools_(), me = duelSide_(p.key, schools);
  const kind = p.kind === 'day' ? 'day' : p.kind === 'bak' ? 'bak' : 'run';
  const dur = kind === 'run' ? ([60, 120, 180].indexOf(Number(p.dur)) >= 0 ? Number(p.dur) : 60)
    : kind === 'bak' ? ([30, 50, 100].indexOf(Number(p.dur)) >= 0 ? Number(p.dur) : 50) : 0;   // bak: 1인당 횟수
  const days = Math.max(1, Math.min(14, Math.round(Number(p.days) || 7)));
  const lock = LockService.getScriptLock(); lock.waitLock(20000);
  try {
    const sh = duelsSheet_(), all = duelRead_(sh), today = today_();
    const open = all.filter(function (x) { return x.host === me && !x.guest && x.deadline >= today; }).length;
    if (open >= 5) throw new Error('아직 상대가 받지 않은 도전장이 5개 있어요. 먼저 받거나 취소한 뒤 만들어 주세요.');
    const used = {}; all.forEach(function (x) { used[x.code] = 1; });
    let code = '';
    for (let t = 0; t < 50 && (!code || used[code]); t++) { code = ''; for (let i = 0; i < 6; i++) code += DUEL_CH_.charAt(Math.floor(Math.random() * DUEL_CH_.length)); }
    const dl = Utilities.formatDate(new Date(Date.now() + days * 86400000), TZ_, 'yyyy-MM-dd');
    sh.appendRow([code, today, kind, dur, dl, me, '', '', '', '', '']);
    sh.getRange(sh.getLastRow(), 2, 1, 1).setNumberFormat('@'); sh.getRange(sh.getLastRow(), 5, 1, 1).setNumberFormat('@');
    sh.getRange(sh.getLastRow(), 2).setValue(today); sh.getRange(sh.getLastRow(), 5).setValue(dl);
    return duelPublic_({ code: code, created: today, kind: kind, dur: dur, deadline: dl, host: me, guest: '', hostRes: null, guestRes: null }, schools);
  } finally { lock.releaseLock(); }
}
function duelFind_(all, code) {
  const c = String(code || '').toUpperCase().replace(/[^A-Z0-9]/g, '');
  const x = all.filter(function (d) { return d.code === c; })[0];
  if (!x) throw new Error('그런 대결 코드가 없어요. 코드를 다시 확인해 주세요.');
  return x;
}
function duelView_(code) { const schools = loadSchools_(); return duelPublic_(duelFind_(duelRead_(duelsSheet_()), code), schools); }
function duelJoin_(p) {
  const schools = loadSchools_(), me = duelSide_(p.key, schools);
  const lock = LockService.getScriptLock(); lock.waitLock(20000);
  try {
    const sh = duelsSheet_(), x = duelFind_(duelRead_(sh), p.code);
    if (x.host === me) throw new Error('우리 학교가 만든 도전장이에요. 상대 학교 선생님께 코드를 보내 주세요.');
    if (x.guest && x.guest !== me) throw new Error('이미 다른 학교가 받은 도전장이에요.');
    if (today_() > x.deadline) throw new Error('기한이 지난 도전장이에요.');
    if (!x.guest) { sh.getRange(x.row, 7).setValue(me); x.guest = me; }
    return duelPublic_(x, schools);
  } finally { lock.releaseLock(); }
}
function duelCancel_(p) {
  const schools = loadSchools_(), me = duelSide_(p.key, schools);
  const lock = LockService.getScriptLock(); lock.waitLock(20000);
  try {
    const sh = duelsSheet_(), x = duelFind_(duelRead_(sh), p.code);
    if (x.host !== me) throw new Error('도전장을 만든 학교만 취소할 수 있어요.');
    if (x.guest) throw new Error('상대 학교가 이미 받은 도전장은 취소할 수 없어요.');
    if (x.hostRes) throw new Error('기록을 걸어 둔 도전장은 취소할 수 없어요.');
    sh.deleteRow(x.row); return { ok: true };
  } finally { lock.releaseLock(); }
}
function duelMine_(p) {
  const schools = loadSchools_(), me = duelSide_(p.key, schools);
  const all = duelRead_(duelsSheet_()).filter(function (x) { return x.host === me || x.guest === me; });
  all.sort(function (a, b) { return a.created < b.created ? 1 : a.created > b.created ? -1 : 0; });
  return { me: me, list: all.slice(0, 30).map(function (x) { const o = duelPublic_(x, schools); o.side = x.host === me ? 'host' : 'guest'; return o; }) };
}
function duelSubmit_(p) {
  const schools = loadSchools_(), me = duelSide_(p.key, schools);
  const lock = LockService.getScriptLock(); lock.waitLock(20000);
  try {
    const sh = duelsSheet_(), x = duelFind_(duelRead_(sh), p.code), today = today_();
    const side = x.host === me ? 'host' : x.guest === me ? 'guest' : '';
    if (!side) throw new Error('우리 학교가 참여한 대결이 아니에요.');
    if (!x.guest && side !== 'host') throw new Error('상대 학교가 아직 도전장을 받지 않았어요.');   // 만든 학교는 먼저 뛰어 기록을 걸어 둘 수 있음 (16판)
    if (today > x.deadline) throw new Error('기한이 지난 대결이에요.');
    if (x[side + 'Res']) throw new Error('이 대결 결과는 이미 보냈어요.');
    const r = p.res || {};
    let res;
    if (x.kind === 'bak') {
      const players = Math.round(Number(r.players)), goal = Math.round(Number(r.goal)), sum = Math.round(Number(r.sum)), ms = Math.round(Number(r.ms));
      if (!(players >= 1 && players <= 60)) throw new Error('뛴 학생 수가 올바르지 않아요.');
      if (Math.round(Number(r.per)) !== x.dur || goal !== Math.max(10, players * x.dur)) throw new Error('대결 종목은 들어온 인원 × ' + x.dur + '회 박이에요. 같은 목표로 깬 판만 보낼 수 있어요.');
      if (Math.round(Number(r.limit)) !== 180) throw new Error('박 터트리기 대결은 시간 제한 3분으로 뛰어요.');
      const ok = r.ok === true && ms > 0 && ms <= 185000;
      if (!(sum >= 0 && sum <= players * 800)) throw new Error('합계가 너무 커요.');
      const sec = ok ? Math.round(ms / 100) / 10 : null;
      res = { ok: ok, sec: sec, sum: sum, goal: goal, players: players, pct: Math.min(100, Math.round(sum / goal * 1000) / 10), avg: ok ? sec : null, at: today, mode: cleanText_(r.mode, 20) };
    } else if (x.kind === 'run') {
      const players = Math.round(Number(r.players)), total = Math.round(Number(r.total));
      if (!(players >= 1 && players <= 60)) throw new Error('뛴 학생 수가 올바르지 않아요.');
      if (Math.round(Number(r.dur)) !== x.dur) throw new Error('대결 종목은 ' + (x.dur / 60) + '분 한 판이에요. 같은 시간으로 뛴 판만 보낼 수 있어요.');
      if (!(total >= 0 && total <= players * x.dur * 4)) throw new Error('합계가 너무 커요.');
      res = { total: total, players: players, avg: Math.round(total / players * 10) / 10, at: today, mode: cleanText_(r.mode, 20) };
    } else {
      const date = String(r.date || '');
      if (!/^\d{4}-\d{2}-\d{2}$/.test(date) || date < x.created || date > today || date > x.deadline) throw new Error('도전장 기간 안의 날짜(오늘까지)를 골라 주세요.');
      const members = Object.keys(schools).filter(function (k) { return schools[k].canon === me; });
      const v = dailySheet_().getDataRange().getValues();
      let cam = 0, parts = 0;
      for (let i = 1; i < v.length; i++) {
        const ds = v[i][1] instanceof Date ? Utilities.formatDate(v[i][1], TZ_, 'yyyy-MM-dd') : String(v[i][1]);
        if (ds === date && members.indexOf(String(v[i][0])) >= 0) { cam += Number(v[i][4]) || 0; parts += Number(v[i][3]) || 0; }
      }
      if (!cam) throw new Error(date + ' 에 카메라로 인증된 기록이 아직 현황판에 없어요. 기록을 넣은 뒤 잠시 기다렸다가 다시 보내 주세요.');
      const reg = (schools[me] && schools[me].registered) || parts;
      res = { date: date, total: cam, players: parts, registered: reg, avg: Math.round(cam / Math.max(1, reg) * 10) / 10, at: today };
    }
    sh.getRange(x.row, side === 'host' ? 8 : 9).setValue(JSON.stringify(res));
    sh.getRange(x.row, side === 'host' ? 10 : 11).setValue(new Date());
    x[side + 'Res'] = res;
    return duelPublic_(x, schools);
  } finally { lock.releaseLock(); }
}
// 현황판: 최근 대결 (상대가 받은 것만, 20개)
function duelList_(month) {
  month = /^\d{4}-\d{2}$/.test(String(month || '')) ? String(month) : '';
  const cache = CacheService.getScriptCache(), ck = 'duels' + (month ? '_' + month : ''), hit = cache.get(ck);
  if (hit) return JSON.parse(hit);
  const schools = loadSchools_();
  const all = duelRead_(duelsSheet_()).filter(function (x) { return x.guest && !(schools[x.host] || {}).hidden && !(schools[x.guest] || {}).hidden; })
    .map(function (x) { return duelNews_(x, schools); }).filter(function (x) { return x.status === 'playing' || x.status === 'done'; });
  const key = function (x) { return x.end || x.created; };
  all.sort(function (a, b) { return key(a) < key(b) ? 1 : key(a) > key(b) ? -1 : 0; });
  const counts = {}; all.forEach(function (x) { counts[x.mon] = (counts[x.mon] || 0) + 1; });
  const out = { month: month, counts: counts, list: (month ? all.filter(function (x) { return x.mon === month; }) : all).slice(0, 60) };
  cache.put(ck, JSON.stringify(out), 60);
  return out;
}

/************ 파이어베이스 거울 (20판) ************
 * 수집기가 학교 키를 확인한 뒤 결과만 파이어베이스(Realtime Database)에 씀 — 학생 이름은 올리지 않음
 *  lm/{방}/info : 실시간 방 정보 (방에 들어온 두 학교 화면만 방 주소를 앎) · lm/{방}/a|b : 두 학교 화면이 직접 쓰는 합계 (규칙: 그 학교 화면 익명 uid만)
 *  board/open/v : 열린 도전장이 바뀐 때 · board/sch/{학교 채널}/v : 그 학교가 낀 도전장이 바뀐 때 (화면은 이 신호를 듣고 postList 를 다시 부름)
 * 스크립트 속성 FB_URL(데이터베이스 주소) · FB_SECRET(데이터베이스 비밀번호)이 없으면 아무것도 하지 않음
 */
function fbCfg_() {
  const P = PropertiesService.getScriptProperties();
  const u = String(P.getProperty('FB_URL') || '').trim().replace(/\/+$/, ''), k = String(P.getProperty('FB_SECRET') || '').trim();
  return /^https:\/\/[a-z0-9.-]+$/i.test(u) && k ? { url: u, secret: k } : null;
}
function fbPatch_(obj) {
  const c = fbCfg_(); if (!c || !obj || !Object.keys(obj).length) return false;
  try { return UrlFetchApp.fetch(c.url + '/.json?auth=' + encodeURIComponent(c.secret), { method: 'patch', contentType: 'application/json', payload: JSON.stringify(obj), muteHttpExceptions: true }).getResponseCode() < 300; }
  catch (e) { return false; }
}
function fbGet_(path) {
  const c = fbCfg_(); if (!c) return null;
  try { const r = UrlFetchApp.fetch(c.url + '/' + path + '.json?auth=' + encodeURIComponent(c.secret), { muteHttpExceptions: true }); return r.getResponseCode() < 300 ? JSON.parse(r.getContentText()) : null; }
  catch (e) { return null; }
}
// 학교마다 바뀌지 않는 긴 채널 이름 (비밀번호로 만든 서명이라 다른 학교가 짐작할 수 없음)
function fbChan_(canon) {
  const c = fbCfg_(); if (!c || !canon) return '';
  return Utilities.base64EncodeWebSafe(Utilities.computeHmacSha256Signature('board:' + canon, c.secret)).replace(/=+$/, '');
}
// 편집기에서 한 번 실행: 외부 연결 권한 허용 + 파이어베이스에 쓰고 읽어 보기 (실행 로그에 결과)
function fbTest() {
  const c = fbCfg_(); if (!c) { Logger.log('FB_URL · FB_SECRET 스크립트 속성이 비었거나 주소 모양이 달라요.'); return; }
  const t = Date.now(), ok = fbPatch_({ 'ping/at': t }), back = fbGet_('ping/at');
  Logger.log(ok && Number(back) === t ? '파이어베이스 연결 성공!' : '연결 실패 — FB_URL 주소와 FB_SECRET(데이터베이스 비밀번호)을 다시 확인해 주세요. (쓰기 ' + ok + ', 읽기 ' + back + ')');
}
function fbBoard_(schs) {
  if (!fbCfg_()) return;
  const o = { 'board/open/v': Date.now() };
  (schs || []).forEach(function (q) { const ch = q && fbChan_(q); if (ch) o['board/sch/' + ch + '/v'] = Date.now(); });
  fbPatch_(o);
}

/************ 실시간 학교 함께 뛰기 (18판) ************
 * 두 학교 선생님 화면(점프 Live·Lite)이 같은 시각에 시작하고, 뛰는 동안 몇 초마다 우리 학교 합계를 올리고 상대 합계를 받아 감.
 * kind: 'vs' = 실시간 대결 (1·2·3분 한 판, 1인당 평균) · 'coop' = 두 학교 함께 박 깨기 (두 학교 들어온 인원 × 1인당 per 회, 3분 안에)
 *       'boss' = 두 학교 함께 보스 잡기 (per = 체력 % 70·100·140, 2·3·5분) · 'tug' = 학교 대항 줄다리기 (1인당 평균, 판마다 '같이 시작', 3판 2승은 화면이 셈) — 25판
 * rv: 상대 숫자 보이기 — 'live' 바로바로 · 'i10'/'i20' 중간에 한 번씩 · 'end' 끝나고 공개 (방을 연 학교가 정함, 함께 박 깨기는 늘 바로바로)
 * 자료는 시트에 남기지 않고 캐시(6시간)에만 — 결과는 두 학교 화면에만 보이고 현황판에는 올리지 않음
 */
const LM_TTL_ = 21600;
function lmGet_(code) { const v = CacheService.getScriptCache().get('LM_' + code); return v ? JSON.parse(v) : null; }
function lmPut_(x) { CacheService.getScriptCache().put('LM_' + x.code, JSON.stringify(x), LM_TTL_); }
function lmCode_(c) { const code = String(c || '').toUpperCase().replace(/[^A-Z0-9]/g, '').slice(0, 6); if (code.length !== 6) throw new Error('방 코드 6자리를 넣어 주세요.'); return code; }
function lmPublic_(x, me) {
  const schools = loadSchools_();
  const side = function (pid, d) { if (!pid) return null; const s = schools[pid] || {}; return { label: s.label || '익명 학교', named: !!s.named, sum: d.sum || 0, players: d.players || 0, fin: !!d.fin, t: d.t || 0 }; };
  const mine = me === x.host ? 'host' : me === x.guest ? 'guest' : '';
  return { code: x.code, kind: x.kind, dur: x.dur, per: x.per, rv: x.rv, start: x.start || 0, id: x.id || '', now: Date.now(), side: mine, post: x.post || '', fb: mine && x.fb && fbCfg_() ? x.fb : '',
    host: side(x.host, x.h || {}), guest: side(x.guest, x.g || {}), round: x.round || 0, left: x.left || '', broke: x.broke || 0 };
}
// 파이어베이스 방: 새 방 주소 (32자) + 6시간 지난 방 치우기
function lmFbNew_(x) {
  if (!fbCfg_()) return;
  x.fb = Utilities.getUuid().replace(/-/g, '');
  const idx = fbGet_('lmIdx') || {}, o = {}; o['lmIdx/' + x.fb] = Date.now();
  Object.keys(idx).forEach(function (k) { if (Date.now() - Number(idx[k]) > LM_TTL_ * 1000) { o['lm/' + k] = null; o['lmIdx/' + k] = null; } });
  fbPatch_(o);
}
// 두 학교 화면의 익명 uid (자기 칸에만 쓰게 하는 규칙에 씀)
function lmUid_(x, me, p) {
  const u = String(p.uid || ''); if (!/^[A-Za-z0-9]{10,128}$/.test(u)) return false;
  if (x.host === me && x.au !== u) { x.au = u; return true; }
  if (x.guest === me && x.bu !== u) { x.bu = u; return true; }
  return false;
}
function lmFbInfo_(x, o) {
  if (!x.fb || !fbCfg_()) return o || {};
  const schools = loadSchools_(), lab = function (pid) { if (!pid) return null; const s = schools[pid] || {}; return { label: s.label || '익명 학교', named: !!s.named }; };
  o = o || {};
  o['lm/' + x.fb + '/info'] = { code: x.code, kind: x.kind, dur: x.dur, per: x.per, rv: x.rv, start: x.start || 0, id: x.id || '', round: x.round || 0, left: x.left || '', post: x.post || '',
    host: lab(x.host), guest: lab(x.guest), aUid: x.au || '', bUid: x.bu || '', at: Date.now() };
  return o;
}
function lmFbSync_(x, o) { if (x.fb) fbPatch_(lmFbInfo_(x, o)); }
// 파이어베이스를 못 쓰는 화면(예전 방식)을 위해: 상대가 파이어베이스에 쓴 합계를 캐시 쪽에 합침
function lmFbMerge_(x) {
  if (!x.fb || !x.start || !fbCfg_()) return;
  const d = fbGet_('lm/' + x.fb); if (!d) return;
  [['a', 'h'], ['b', 'g']].forEach(function (q) { const v = d[q[0]], c = x[q[1]] || {}; if (v && (Number(v.t) || 0) > (c.t || 0)) x[q[1]] = { sum: Number(v.sum) || 0, players: Number(v.players) || 0, fin: !!v.fin, t: Number(v.t) || 0 }; });
  [d.a, d.b].forEach(function (v) { const br = v && Number(v.broke) || 0; if (x.kind !== 'vs' && br > 0 && (!x.broke || br < x.broke)) x.broke = br; });
}
function lmOpen_(p) {
  const schools = loadSchools_(), me = duelSide_(p.key, schools);
  const kind = ['coop', 'boss', 'tug'].indexOf(p.kind) >= 0 ? p.kind : 'vs';
  const dur = kind === 'coop' ? 180 : kind === 'boss' ? ([120, 180, 300].indexOf(Number(p.dur)) >= 0 ? Number(p.dur) : 180) : ([60, 120, 180].indexOf(Number(p.dur)) >= 0 ? Number(p.dur) : 60);
  const per = kind === 'coop' ? ([30, 50, 100].indexOf(Number(p.per)) >= 0 ? Number(p.per) : 50) : kind === 'boss' ? ([70, 100, 140].indexOf(Number(p.per)) >= 0 ? Number(p.per) : 100) : 0;
  const rv = kind !== 'vs' ? 'live' : (['live', 'i10', 'i20', 'end'].indexOf(p.rv) >= 0 ? p.rv : 'live');
  const lock = LockService.getScriptLock(); lock.waitLock(20000);
  try {
    let code = '';
    for (let t = 0; t < 30 && (!code || lmGet_(code)); t++) { code = ''; for (let i = 0; i < 6; i++) code += DUEL_CH_.charAt(Math.floor(Math.random() * DUEL_CH_.length)); }
    const x = { code: code, kind: kind, dur: dur, per: per, rv: rv, host: me, guest: '', start: 0, id: '', h: {}, g: {}, round: 0, made: Date.now() };
    lmFbNew_(x); lmUid_(x, me, p);
    lmPut_(x); lmFbSync_(x);
    return lmPublic_(x, me);
  } finally { lock.releaseLock(); }
}
function lmJoin_(p) {
  const schools = loadSchools_(), me = duelSide_(p.key, schools), code = lmCode_(p.code);
  const lock = LockService.getScriptLock(); lock.waitLock(20000);
  try {
    const x = lmGet_(code); if (!x) throw new Error('없거나 끝난 방이에요. 코드를 다시 확인해 주세요.');
    if (x.host === me) { if (lmUid_(x, me, p)) { lmPut_(x); lmFbSync_(x); } return lmPublic_(x, me); }   // 연 학교가 다시 들어옴
    if (x.guest && x.guest !== me) throw new Error('이미 다른 학교가 들어온 방이에요.');
    x.guest = me; x.left = ''; lmUid_(x, me, p); lmPut_(x); lmFbSync_(x);
    return lmPublic_(x, me);
  } finally { lock.releaseLock(); }
}
// 연 학교가 '같이 시작' → 20초 뒤 두 화면이 함께 시작 (학생 기기 카운트다운 5초 포함). 같은 방에서 여러 판 가능
function lmStart_(p) {
  const schools = loadSchools_(), me = duelSide_(p.key, schools), code = lmCode_(p.code);
  const lock = LockService.getScriptLock(); lock.waitLock(20000);
  try {
    const x = lmGet_(code); if (!x) throw new Error('없거나 끝난 방이에요.');
    if (x.host !== me) throw new Error('방을 연 학교 선생님이 시작해요.');
    if (!x.guest) throw new Error('상대 학교가 아직 들어오지 않았어요.');
    const early = p.done && (x.kind === 'boss' || x.kind === 'tug') && Date.now() > x.start + 5000;   // 보스·줄다리기가 일찍 끝나 두 학교 결과가 다 모인 뒤
    if (!early && x.start && Date.now() < x.start + x.dur * 1000 + 20000) throw new Error('지금 판이 아직 끝나지 않았어요.');
    x.round = (x.round || 0) + 1; x.start = Date.now() + 20000; x.id = 'm' + x.code + x.round;
    x.h = {}; x.g = {}; x.broke = 0;
    if (p.dur && x.kind === 'vs' && [60, 120, 180].indexOf(Number(p.dur)) >= 0) x.dur = Number(p.dur);
    if (p.rv && x.kind === 'vs' && ['live', 'i10', 'i20', 'end'].indexOf(p.rv) >= 0) x.rv = p.rv;
    lmUid_(x, me, p); lmPut_(x);
    if (x.fb) { const o = {}; o['lm/' + x.fb + '/a'] = null; o['lm/' + x.fb + '/b'] = null; lmFbSync_(x, o); }
    return lmPublic_(x, me);
  } finally { lock.releaseLock(); }
}
// 뛰는 동안 우리 학교 합계 올리기 (fin: 이 판이 끝나 마지막 숫자)
function lmPush_(p) {
  const schools = loadSchools_(), me = duelSide_(p.key, schools), code = lmCode_(p.code);
  const lock = LockService.getScriptLock(); lock.waitLock(20000);
  try {
    const x = lmGet_(code); if (!x) throw new Error('없거나 끝난 방이에요.');
    const k = x.host === me ? 'h' : x.guest === me ? 'g' : ''; if (!k) throw new Error('이 방에 들어온 학교가 아니에요.');
    lmFbMerge_(x);
    if (p.id !== x.id) return lmPublic_(x, me);   // 지난 판 숫자는 받지 않음
    const players = Math.round(Number(p.players)) || 0, sum = Math.round(Number(p.sum)) || 0;
    if (players < 0 || players > 60 || sum < 0 || sum > Math.max(1, players) * x.dur * 4) throw new Error('합계가 올바르지 않아요.');
    const d = x[k] || {}; if (d.fin) return lmPublic_(x, me);
    x[k] = { sum: Math.max(sum, d.sum || 0), players: Math.max(players, d.players || 0), fin: !!p.fin, t: Date.now() };
    const br = Math.round(Number(p.broke)) || 0;   // 함께 박 깨기: 박이 깨진 때(시작부터 ms) — 먼저 알린 쪽 값으로 두 화면이 같은 시간을 보여 줌
    if (x.kind !== 'vs' && br > 0 && br <= x.dur * 1000 + 5000 && !x.broke) x.broke = br;
    lmPut_(x);
    if (x.fb && fbCfg_()) { const o = {}, v = x[k]; o['lm/' + x.fb + '/' + (k === 'h' ? 'a' : 'b')] = { sum: v.sum, players: v.players, fin: v.fin, broke: x.kind !== 'vs' && br > 0 ? br : 0, t: v.t }; fbPatch_(o); }
    return lmPublic_(x, me);
  } finally { lock.releaseLock(); }
}
function lmState_(p) {
  const schools = loadSchools_(), me = duelSide_(p.key, schools), code = lmCode_(p.code);
  const x = lmGet_(code); if (!x) throw new Error('없거나 끝난 방이에요.');
  if (lmUid_(x, me, p)) { lmPut_(x); lmFbSync_(x); }
  if (!p.uid) lmFbMerge_(x);   // 예전 방식 화면만 (파이어베이스 화면은 직접 들음)
  return lmPublic_(x, me);
}
function lmLeave_(p) {
  const schools = loadSchools_(), me = duelSide_(p.key, schools), code = lmCode_(p.code);
  const lock = LockService.getScriptLock(); lock.waitLock(20000);
  try {
    const x = lmGet_(code); if (!x) return { ok: true };
    if (x.host === me) { CacheService.getScriptCache().remove('LM_' + code); if (x.fb) { const o = {}; o['lm/' + x.fb] = null; o['lmIdx/' + x.fb] = null; fbPatch_(o); } return { ok: true }; }
    if (x.guest === me) { x.guest = ''; x.left = 'guest'; x.g = {}; x.bu = ''; lmPut_(x); if (x.fb) { const o = {}; o['lm/' + x.fb + '/b'] = null; lmFbSync_(x, o); } }
    return { ok: true };
  } finally { lock.releaseLock(); }
}

/************ 도전장 게시판 (19판) ************
 * 열린 도전장: 한 학교가 종목·학년·인원·기한(·실시간이면 가능한 요일·시각)을 올리면 아무 학교나 '받기'
 *  - 각자 편한 때 뛰는 종목(run·bak·day): 받으면 바로 도전장 대결(Duels)로 이어짐
 *  - 실시간 종목(lvs 실시간 대결 · lcoop 함께 박 깨기 · lboss 함께 보스 잡기 · ltug 학교 대항 줄다리기): 받는 학교가 겹치는 시간 하나를 제안 → 버튼으로 주고받아 약속
 *    약속한 때 점프 Live의 '학교와 함께'가 lmForPost 로 이 두 학교 방을 바로 엶
 * 글은 정해진 문구(say 번호)와 버튼(t)으로만 주고받음 — 자유 글 없음. 운영자는 Hidden 칸에 1을 넣어 숨김
 * slots: '요일-시' (요일 1=월~5=금, 시 9·10·11·13·14) · 약속 시간: 'YYYY-MM-DD|시'
 */
const SH_POSTS = 'Posts';
const POST_HEADER_ = ['Id', 'Created', 'Host', 'Kind', 'Dur', 'Per', 'Rv', 'Grade', 'Players', 'Deadline', 'Slots', 'Say', 'Status', 'Guest', 'Duel', 'Lm', 'Thread', 'Promise', 'Hidden'];
const POST_KINDS_ = ['run', 'bak', 'day', 'lvs', 'lcoop', 'lboss', 'ltug'];
const POST_HOURS_ = [9, 10, 11, 13, 14];
const POST_REPLIES_ = ['propose', 'ok', 'ready', 'late', 'cant', 'thanks'];
const POST_OPEN_MAX_ = 3;
function postsSheet_() { return sheet_(SH_POSTS, POST_HEADER_); }
function postRt_(k) { return ['lvs', 'lcoop', 'lboss', 'ltug'].indexOf(k) >= 0; }
function postRead_(sh) {
  const v = sh.getDataRange().getValues(), out = [];
  const j = function (x, d) { try { return x ? JSON.parse(x) : d; } catch (e) { return d; } };
  const ds = function (x) { return x instanceof Date ? Utilities.formatDate(x, TZ_, 'yyyy-MM-dd') : String(x || ''); };
  for (let i = 1; i < v.length; i++) {
    const r = v[i]; if (!r[0]) continue;
    out.push({ row: i + 1, id: String(r[0]), created: Number(r[1]) || 0, host: String(r[2]), kind: String(r[3]), dur: Number(r[4]) || 0, per: Number(r[5]) || 0, rv: String(r[6] || ''),
      grade: String(r[7] || ''), players: Number(r[8]) || 0, deadline: ds(r[9]), slots: j(r[10], []), say: Number(r[11]) || 0, status: String(r[12] || 'open'),
      guest: String(r[13] || ''), duel: String(r[14] || ''), lm: String(r[15] || ''), thread: j(r[16], []), promise: String(r[17] || ''), hidden: !!r[18] });
  }
  return out;
}
function postWrite_(sh, x) {
  sh.getRange(x.row, 13, 1, 6).setValues([[x.status, x.guest, x.duel, x.lm, JSON.stringify(x.thread || []), x.promise || '']]);
}
function postFind_(all, id) { const x = all.filter(function (p) { return p.id === String(id || ''); })[0]; if (!x || x.hidden) throw new Error('없거나 내려간 도전장이에요.'); return x; }
function postDow_(date) { return Number(Utilities.formatDate(new Date(date + 'T12:00:00+09:00'), TZ_, 'u')); }   // 1=월 … 7=일
// 약속 시간이 이 도전장 가능 시간 안이고, 아직 지나지 않았고, 기한(+7일 여유) 안인지
function postSlotOk_(x, slot) {
  const m = /^(\d{4}-\d{2}-\d{2})\|(\d{1,2})$/.exec(String(slot || '')); if (!m) return false;
  const d = m[1], h = Number(m[2]), dow = postDow_(d);
  if (POST_HOURS_.indexOf(h) < 0 || dow > 5) return false;
  if ((x.slots || []).indexOf(dow + '-' + h) < 0) return false;
  const nowH = Number(Utilities.formatDate(new Date(), TZ_, 'H')), today = today_();
  if (d < today || (d === today && h <= nowH)) return false;
  const last = Utilities.formatDate(new Date(new Date(x.deadline + 'T12:00:00+09:00').getTime() + 7 * 86400000), TZ_, 'yyyy-MM-dd');
  return d <= last;
}
function postPublic_(x, schools, me) {
  const lab = function (pid) { if (!pid) return null; const s = schools[pid] || {}; return { label: s.label || '익명 학교', named: !!s.named }; };
  const side = x.host === me ? 'host' : x.guest === me ? 'guest' : '';
  const o = { id: x.id, kind: x.kind, dur: x.dur, per: x.per, rv: x.rv, grade: x.grade, players: x.players, deadline: x.deadline, slots: x.slots, say: x.say,
    status: x.status, host: lab(x.host), guest: lab(x.guest), side: side, promise: x.promise, created: x.created };
  if (side) { o.thread = x.thread || []; o.duel = x.duel; }
  return o;
}
function postCreate_(p) {
  const schools = loadSchools_(), me = duelSide_(p.key, schools);
  const kind = POST_KINDS_.indexOf(p.kind) >= 0 ? p.kind : 'run';
  const dur = kind === 'lboss' ? ([120, 180, 300].indexOf(Number(p.dur)) >= 0 ? Number(p.dur) : 180) : kind === 'run' || kind === 'lvs' || kind === 'ltug' ? ([60, 120, 180].indexOf(Number(p.dur)) >= 0 ? Number(p.dur) : 60) : kind === 'bak' || kind === 'lcoop' ? 180 : 0;
  const per = kind === 'bak' || kind === 'lcoop' ? ([30, 50, 100].indexOf(Number(p.per)) >= 0 ? Number(p.per) : 50) : 0;
  const rv = kind === 'lvs' ? (['live', 'i10', 'i20', 'end'].indexOf(p.rv) >= 0 ? p.rv : 'live') : '';
  const days = [3, 5, 7, 14].indexOf(Number(p.days)) >= 0 ? Number(p.days) : 7;
  const slots = postRt_(kind) ? (Array.isArray(p.slots) ? p.slots : []).map(String).filter(function (s) { const m = /^([1-5])-(\d{1,2})$/.exec(s); return m && POST_HOURS_.indexOf(Number(m[2])) >= 0; }).slice(0, 25) : [];
  if (postRt_(kind) && !slots.length) throw new Error('실시간 종목은 우리 학교가 뛸 수 있는 시간을 하나 이상 골라 주세요.');
  const grade = cleanText_(p.grade, 6), players = Math.max(1, Math.min(60, Math.round(Number(p.players)) || 0)), say = Math.max(0, Math.min(9, Math.round(Number(p.say)) || 0));
  const lock = LockService.getScriptLock(); lock.waitLock(20000);
  try {
    const sh = postsSheet_(), all = postRead_(sh), today = today_();
    if (all.filter(function (x) { return x.host === me && x.status === 'open' && x.deadline >= today && !x.hidden; }).length >= POST_OPEN_MAX_) throw new Error('열린 도전장은 ' + POST_OPEN_MAX_ + '개까지 걸어 둘 수 있어요. 하나를 내린 뒤 올려 주세요.');
    const id = 'P' + Date.now().toString(36).toUpperCase() + Math.floor(Math.random() * 1296).toString(36).toUpperCase();
    const dl = Utilities.formatDate(new Date(Date.now() + days * 86400000), TZ_, 'yyyy-MM-dd');
    sh.appendRow([id, Date.now(), me, kind, dur, per, rv, grade, players, dl, JSON.stringify(slots), say, 'open', '', '', '', '[]', '', '']);
    sh.getRange(sh.getLastRow(), 10).setNumberFormat('@'); sh.getRange(sh.getLastRow(), 10).setValue(dl);
    fbBoard_([me]);
    return postPublic_({ id: id, created: Date.now(), host: me, kind: kind, dur: dur, per: per, rv: rv, grade: grade, players: players, deadline: dl, slots: slots, say: say, status: 'open', guest: '', thread: [], promise: '' }, schools, me);
  } finally { lock.releaseLock(); }
}
function postList_(p) {
  const schools = loadSchools_(), me = duelSide_(p.key, schools), today = today_();
  const all = postRead_(postsSheet_()).filter(function (x) { return !x.hidden && !(schools[x.host] || {}).hidden; });
  const open = all.filter(function (x) { return x.status === 'open' && x.deadline >= today && x.host !== me; })
    .sort(function (a, b) { return b.created - a.created; }).slice(0, 40).map(function (x) { return postPublic_(x, schools, me); });
  const old = Utilities.formatDate(new Date(Date.now() - 14 * 86400000), TZ_, 'yyyy-MM-dd');
  const mine = all.filter(function (x) { return (x.host === me || x.guest === me) && x.status !== 'closed' && (x.deadline >= old || (x.promise && x.promise.slice(0, 10) >= old)); })
    .sort(function (a, b) { return b.created - a.created; }).slice(0, 30).map(function (x) { return postPublic_(x, schools, me); });
  return { v: COLLECTOR_VERSION, me: me, today: today, hour: Number(Utilities.formatDate(new Date(), TZ_, 'H')), open: open, mine: mine, chan: fbChan_(me) };
}
function postTake_(p) {
  const schools = loadSchools_(), me = duelSide_(p.key, schools);
  const lock = LockService.getScriptLock(); lock.waitLock(20000);
  try {
    const sh = postsSheet_(), x = postFind_(postRead_(sh), p.id), today = today_();
    if (x.host === me) throw new Error('우리 학교가 올린 도전장이에요.');
    if (x.status !== 'open' || x.deadline < today) throw new Error('이미 다른 학교가 받았거나 기한이 지난 도전장이에요.');
    x.guest = me; x.status = 'taken';
    if (postRt_(x.kind)) {
      if (!postSlotOk_(x, p.slot)) throw new Error('이 도전장의 가능한 시간 중에서 골라 주세요.');
      const gs = (Array.isArray(p.myslots) ? p.myslots : []).map(String).filter(function (q) { return /^[1-5]-(9|10|11|13|14)$/.test(q); }).slice(0, 25);   // 받은 학교 가능 시간 (다른 시간 제안할 때 겹치는 시간 찾기)
      x.thread = [{ by: 'g', t: 'propose', s: String(p.slot), gs: gs, at: Date.now() }];
    } else {
      // 각자 편한 때 뛰는 종목: 바로 도전장 대결로 (상대가 이미 받은 상태)
      const dsh = duelsSheet_(), used = {}; duelRead_(dsh).forEach(function (d) { used[d.code] = 1; });
      let code = ''; for (let t = 0; t < 50 && (!code || used[code]); t++) { code = ''; for (let i = 0; i < 6; i++) code += DUEL_CH_.charAt(Math.floor(Math.random() * DUEL_CH_.length)); }
      dsh.appendRow([code, today, x.kind, x.kind === 'bak' ? x.per : x.dur, x.deadline, x.host, me, '', '', '', '']);
      dsh.getRange(dsh.getLastRow(), 2, 1, 1).setNumberFormat('@'); dsh.getRange(dsh.getLastRow(), 5, 1, 1).setNumberFormat('@');
      dsh.getRange(dsh.getLastRow(), 2).setValue(today); dsh.getRange(dsh.getLastRow(), 5).setValue(x.deadline);
      x.duel = code; x.thread = [{ by: 'g', t: 'take', at: Date.now() }];
      CacheService.getScriptCache().remove('duels');
    }
    postWrite_(sh, x); fbBoard_([x.host, x.guest]);
    return postPublic_(x, schools, me);
  } finally { lock.releaseLock(); }
}
function postReply_(p) {
  const schools = loadSchools_(), me = duelSide_(p.key, schools), t = String(p.t || '');
  if (POST_REPLIES_.indexOf(t) < 0) throw new Error('알 수 없는 답이에요.');
  const lock = LockService.getScriptLock(); lock.waitLock(20000);
  try {
    const sh = postsSheet_(), x = postFind_(postRead_(sh), p.id);
    const by = x.host === me ? 'h' : x.guest === me ? 'g' : ''; if (!by) throw new Error('우리 학교가 참여한 도전장이 아니에요.');
    if (x.status !== 'taken') throw new Error('지금은 답할 수 없는 도전장이에요.');
    const th = x.thread || [], e = { by: by, t: t, at: Date.now() };
    if (t === 'propose') { if (!postRt_(x.kind) || !postSlotOk_(x, p.slot)) throw new Error('이 도전장의 가능한 시간 중에서 골라 주세요.'); e.s = String(p.slot); x.promise = ''; }
    if (t === 'ok') {
      const last = th.filter(function (m) { return m.t === 'propose'; }).pop();
      if (!last || last.by === by) throw new Error('상대 학교가 제안한 시간이 없어요.');
      if (!postSlotOk_(x, last.s)) throw new Error('제안된 시간이 지났어요. 다른 시간을 제안해 주세요.');
      e.s = last.s; x.promise = last.s;
    }
    if (t === 'cant') {   // 이번엔 어려워요 — 기한이 남았으면 다시 열린 도전장으로
      const was = x.guest;
      x.guest = ''; x.thread = []; x.promise = ''; x.lm = ''; x.status = x.deadline >= today_() && !x.duel ? 'open' : 'closed';
      postWrite_(sh, x); fbBoard_([x.host, was]); return postPublic_(x, schools, me);
    }
    th.push(e); x.thread = th.slice(-40);
    postWrite_(sh, x); fbBoard_([x.host, x.guest]);
    return postPublic_(x, schools, me);
  } finally { lock.releaseLock(); }
}
function postCancel_(p) {
  const schools = loadSchools_(), me = duelSide_(p.key, schools);
  const lock = LockService.getScriptLock(); lock.waitLock(20000);
  try {
    const sh = postsSheet_(), x = postFind_(postRead_(sh), p.id);
    if (x.host !== me) throw new Error('도전장을 올린 학교만 내릴 수 있어요.');
    if (x.status !== 'open') throw new Error('다른 학교가 이미 받은 도전장은 내릴 수 없어요. 대화에서 \'이번엔 어려워요\'를 눌러 주세요.');
    x.status = 'closed'; postWrite_(sh, x); fbBoard_([me]); return { ok: true };
  } finally { lock.releaseLock(); }
}
// 약속한 실시간 대결: 두 학교 방(18판 LM)을 바로 열거나 이어 줌 — 도전장을 올린 학교가 '같이 시작'
function lmForPost_(p) {
  const schools = loadSchools_(), me = duelSide_(p.key, schools);
  const lock = LockService.getScriptLock(); lock.waitLock(20000);
  try {
    const sh = postsSheet_(), x = postFind_(postRead_(sh), p.id);
    if (x.host !== me && x.guest !== me) throw new Error('우리 학교가 참여한 도전장이 아니에요.');
    if (!postRt_(x.kind) || x.status !== 'taken' || !x.promise) throw new Error('아직 약속이 잡히지 않은 대결이에요.');
    let st = x.lm ? lmGet_(x.lm) : null;
    if (!st) {
      let code = ''; for (let t = 0; t < 30 && (!code || lmGet_(code)); t++) { code = ''; for (let i = 0; i < 6; i++) code += DUEL_CH_.charAt(Math.floor(Math.random() * DUEL_CH_.length)); }
      st = { code: code, kind: { lcoop: 'coop', lboss: 'boss', ltug: 'tug' }[x.kind] || 'vs', dur: x.kind === 'lcoop' ? 180 : x.dur, per: x.kind === 'lcoop' ? x.per : x.kind === 'lboss' ? 100 : 0, rv: x.kind !== 'lvs' ? 'live' : (x.rv || 'live'),
        host: x.host, guest: x.guest, start: 0, id: '', h: {}, g: {}, round: 0, made: Date.now(), post: x.id };
      lmFbNew_(st); lmUid_(st, me, p);
      lmPut_(st); lmFbSync_(st); x.lm = code; postWrite_(sh, x);
    } else if (lmUid_(st, me, p)) { lmPut_(st); lmFbSync_(st); }
    return lmPublic_(st, me);
  } finally { lock.releaseLock(); }
}
// 학생 화면: 우리 학교 약속 잡힌 대결 · 진행 중인 도전 · 기다리는 도전장 (학교 공개 번호로, 키 없이)
function postsForStudents_(pid) {
  const schools = loadSchools_(), s = schools[String(pid || '')]; if (!s || s.hidden) return { list: [] };
  const me = s.canon, today = today_();
  const lab = function (q) { const t = schools[q] || {}; return t.label || '익명 학교'; };
  const L = [];
  postRead_(postsSheet_()).forEach(function (x) {
    if (x.hidden || (x.host !== me && x.guest !== me)) return;
    const other = x.host === me ? x.guest : x.host;
    if (x.status === 'taken' && postRt_(x.kind) && x.promise && x.promise.slice(0, 10) >= today) L.push({ t: 'promise', other: lab(other), kind: x.kind, dur: x.dur, per: x.per, when: x.promise });
    else if (x.status === 'taken' && !postRt_(x.kind) && x.deadline >= today) L.push({ t: 'playing', other: lab(other), kind: x.kind, dur: x.dur, per: x.per, deadline: x.deadline });
    else if (x.status === 'taken' && postRt_(x.kind) && !x.promise && x.deadline >= today) L.push({ t: 'arranging', other: lab(other), kind: x.kind, dur: x.dur, per: x.per });
    else if (x.status === 'open' && x.host === me && x.deadline >= today) L.push({ t: 'waiting', kind: x.kind, dur: x.dur, per: x.per, deadline: x.deadline });
  });
  L.sort(function (a, b) { const o = { promise: 0, playing: 1, arranging: 2, waiting: 3 }; return o[a.t] - o[b.t] || String(a.when || a.deadline || '').localeCompare(String(b.when || b.deadline || '')); });
  return { list: L.slice(0, 3) };
}
