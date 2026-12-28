/*************************************************************
 * 줄넘기 기록 관리 v2 — 클럽용 껍데기 (스포츠클럽·태권도장 등)
 * 화면: musicalpe.github.io/jumprope/club · 전국 현황판: Jump Earth! 클럽 리그 (클럽 현황판과 따로)
 * ------------------------------------------------------------
 * 이 파일 하나만 스프레드시트의 Apps Script 에 붙여넣고 웹앱으로 배포하면 됩니다.
 * 화면은 GitHub(musicalpe.github.io/jumprope)에서 열리고, 이 파일은 뒤에서
 * 학생·기록·설정을 시트에 읽고 쓰는 일만 합니다. 화면이 새 판으로 바뀌어도
 * 이 파일은 그대로 두면 됩니다. (껍데기를 바꿔야 할 때는 화면이 알려줍니다)
 *
 * 배포 설정: 다음 사용자로 실행 = 나, 액세스 권한 = 모든 사용자
 *************************************************************/

const SHELL_VERSION = 14;                      // 껍데기 판 (화면이 확인함)  14: 전국 현황판에 '보내지 않기'로 고른 학생은 보내지 않음  13: AI 응원 문구에 학생 이름을 보내지 않음 — 반 전체 수치만 보내고 반 전체를 응원  2: 새 클럽은 승인 절차 기본 켜짐, 카메라 기록은 기본 바로 승인  3: 급수(Levels 시트)  4: 전국 현황판 비밀 키를 학생 화면에 내보내지 않음(오늘 기록은 이 껍데기가 직접 보냄)  5: 한 번에 최고 연속(스마트 줄넘기·카메라 판정기) 기록·전국 현황판 보고  6: 점프 Live (Lite) — 클럽 시트만으로 수업 방(바깥 서버 없이) · 학생 방(친구들과 함께 뛰기, 기록은 승인 대기)  7: 나와의 대결 — 점프 Live 판 길이(Dur 열)·내 N분 최고, 기록을 넣을 때 하루 최고·연속 최고 갱신 알림  8: 각자 기기로 대결 — 학생 방 방식(다 같이·1대1·2대2)과 인원 제한, 나가면 명단에서 빠짐  9: 스마트 줄넘기(내 줄넘기로 뛰기) 기록도 카메라처럼 기본으로 바로 승인 (기기가 센 기록 — 관리자 설정의 '바로 반영'을 끄면 승인 대기)  10: 선생님도 뛰기 — 0번(담임 5-1-0, 전담 0-0-0)은 전국 현황판에 '선생님'으로 보내고 등록 학생 수에서 뺌  11: 졸업·전학·진급 — 명단에서 빠진 학생(학년 칸 '졸업2026'·'전학2026')은 등록 학생 수에서 빼고, 새 학년 명단을 한 번에 바꾸는 updateStudentsBulk  12: 학생이 고른 동물을 시트에 기억 (다른 기기·점프 Live 레이싱에서도 내 동물) — setStudentPet · getPetsPublic
const APP_URL = 'https://musicalpe.github.io/jumprope/club/';
const BETA_URL = 'https://musicalpe.github.io/jumprope/club/';

const SHEET_STUDENTS = 'Students';
const SHEET_RECORDS  = 'Records';
const SHEET_LEVELS   = 'Levels';   // 3판: 급수 인증 (교사가 통과시킨 항목 한 줄씩)
const TOKEN_TTL_SEC   = 24 * 60 * 60; // 관리자 토큰 유효시간: 하루 (수업 중 점프 Live 와 이어진 채로)
const DEFAULT_DAILY_GOAL = 100;  // 하루 목표 줄넘기 횟수 (관리자가 바꾸지 않았을 때 기본값)

function getDailyGoal_() {
  const saved = PropertiesService.getScriptProperties().getProperty('DAILY_GOAL');
  const n = Number(saved);
  return (saved && n > 0) ? n : DEFAULT_DAILY_GOAL;
}

// 학생 관리 화면(관리자 메뉴)에서 오늘의 목표를 조회/설정할 때 사용
function getDailyGoal() {
  return getDailyGoal_();
}

function setDailyGoal(token, value) {
  if (!checkAdminToken_(token)) throw new Error('권한이 없습니다.');
  const n = Number(value);
  if (!n || n <= 0) return { ok: false, message: '1 이상의 숫자를 입력하세요.' };
  PropertiesService.getScriptProperties().setProperty('DAILY_GOAL', String(Math.round(n)));
  return { ok: true, goal: Math.round(n) };
}

/************ 입구 ************/
// 1) ?api=rope_x_who / rope_x_save : 줄넘기 판정기(카메라) 연동
// 2) 그 밖의 주소로 열면 : "프로그램 열기" 안내 화면 (화면은 GitHub 에 있음)
function doGet(e) {
  const q = (e && e.parameter) || {};
  if (q.api) return handleCameraApi_(q);
  const self = ScriptApp.getService().getUrl();
  const app = APP_URL + '?s=' + encodeURIComponent(self);
  const beta = BETA_URL + '?s=' + encodeURIComponent(self);
  const html =
    '<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">' +
    '<style>body{font-family:Pretendard,"Malgun Gothic",sans-serif;background:#F3F5F8;margin:0;padding:24px;color:#1F2937}' +
    '.c{max-width:560px;margin:30px auto;background:#fff;border-radius:18px;box-shadow:0 4px 18px rgba(0,0,0,.06);overflow:hidden}' +
    '.h{background:linear-gradient(135deg,#F26A3D,#FF8A65);color:#fff;padding:22px 24px}.h h1{margin:0 0 4px;font-size:22px}.h p{margin:0;opacity:.9}' +
    '.b{padding:22px 24px;line-height:1.6}a.btn{display:block;text-align:center;background:#F26A3D;color:#fff;text-decoration:none;font-weight:800;padding:14px;border-radius:12px;font-size:17px;margin:14px 0}' +
    'code{display:block;background:#F3F4F6;padding:10px;border-radius:8px;word-break:break-all;font-size:12px}small{color:#6B7280}</style></head><body>' +
    '<div class="c"><div class="h"><h1>🏆 줄넘기 기록 관리 · 클럽</h1><p>껍데기 설치 완료 · 껍데기 판 ' + SHELL_VERSION + '</p></div><div class="b">' +
    '<p>이 주소는 <b>설치 확인용</b>이에요. 프로그램은 아래 버튼으로 엽니다. 열린 주소를 <b>즐겨찾기</b>해 두고, 학생들에게는 관리자 메뉴의 <b>QR</b>로 알려 주세요.</p>' +
    '<a class="btn" href="' + app + '" target="_top">프로그램 열기 →</a>' +
    '<small>프로그램 주소</small><code>' + app + '</code>' +
    '</div></div></body></html>';
  return HtmlService.createHtmlOutput(html).setTitle('줄넘기 기록 관리 — 설치 확인')
    .addMetaTag('viewport', 'width=device-width, initial-scale=1');
}

// 화면(GitHub)에서 오는 요청: POST 본문 {"fn":"함수이름","args":[...]} → {"ok":true,"result":...}
const RPC_ALLOW_ = [
  'ping', 'getAppSettingsPublic', 'setAppSettings', 'getExtraSettings', 'setExtraSettings', 'getAllDataAdmin',
  'getDailyGoal', 'setDailyGoal', 'getJumpTypes', 'setJumpTypes', 'resetAllRecords',
  'verifyAdminPassword', 'changeAdminPassword', 'getAllStudents', 'addStudent', 'addStudentsBulk', 'updateStudent', 'updateStudentsBulk',
  'updateStudentOrder', 'deleteStudent', 'getAllStudentsPublic', 'getStudentsSummary', 'getStudentDetailAuthed',
  'addRecord', 'getTodaySummaryPublic', 'getWeekSummaryPublic', 'getStreakSummaryPublic', 'getPendingRecordsPublic',
  'getRecentRecordsPublic', 'getPendingRecords', 'approveRecord', 'rejectRecord', 'getStudentRecordsForAdmin',
  'updateRecordAdmin', 'deleteRecordAdmin', 'getTheme', 'setTheme', 'getCameraSettings', 'getCameraSettingsAdmin',
  'setCameraSettings', 'issueCameraToken', 'generateMotivationMessage', 'getGeminiModelList', 'getMotivationSettings',
  'saveGeminiApiKey', 'regenerateMotivationNow', 'getLevelsPublic', 'saveLevelPasses',
  'getExtraSettingsAdmin', 'getSheetUrlAdmin', 'natReportToday', 'addLiveRecordsAdmin', 'getLiveBestsAdmin',
  'liteOpenRoom', 'liteSetControl', 'litePull', 'liteCloseRoom', 'liteInfo', 'liteSend', 'liteStuOpen', 'liteStuJoin', 'liteStuBoard', 'liteStuLeave',
  'setStudentPet', 'getPetsPublic'
];
function doPost(e) {
  let out;
  try {
    const body = JSON.parse((e && e.postData && e.postData.contents) || '{}');
    const fn = String(body.fn || '');
    if (RPC_ALLOW_.indexOf(fn) === -1) throw new Error('알 수 없는 요청: ' + fn);
    const g = (typeof globalThis !== 'undefined') ? globalThis : this;
    const f = g[fn];
    if (typeof f !== 'function') throw new Error('이 껍데기에 없는 기능입니다: ' + fn + ' (껍데기를 새 판으로 바꿔 주세요)');
    const args = Array.isArray(body.args) ? body.args : [];
    out = { ok: true, result: f.apply(null, args) };
  } catch (err) {
    out = { ok: false, error: String((err && err.message) || err) };
  }
  return ContentService.createTextOutput(JSON.stringify(out)).setMimeType(ContentService.MimeType.JSON);
}

// 로그인한 선생님에게만 이 시트 주소를 알려 줌 (화면의 '껍데기 새 판으로 바꾸는 법' 안내에서 내 시트 열기)
function getSheetUrlAdmin(token) {
  if (!checkAdminToken_(token)) throw new Error('권한이 없습니다.');
  return getSS_().getUrl();
}

function ping() {
  return { shell: SHELL_VERSION, lite: 2, appUrl: APP_URL, self: ScriptApp.getService().getUrl(), title: getSS_().getName() };
}

/************ 점프 Live (Lite)·점프 라이브 — 선생님 화면이 끝난 회차 결과를 한꺼번에 기록 ************
 * rows: [{ id: 학생ID, count: 횟수, best: 한 번에 최고 연속(5판) }, ...]  · 선생님이 지켜본 카메라·스마트 줄넘기 기록이므로 승인된 카메라 기록으로 넣음
 * runId 가 같은 요청이 다시 오면(다시 보내기) 두 번 넣지 않음 */
function addLiveRecordsAdmin(token, typeStr, rows, runId, durSec) {
  if (!checkAdminToken_(token)) throw new Error('권한이 없습니다. 관리자 비밀번호로 다시 로그인해 주세요.');
  const type = String(typeStr || '').trim();
  if (!type) throw new Error('줄넘기 종류를 고르세요.');
  if (!Array.isArray(rows) || rows.length > 100) throw new Error('결과 형식이 올바르지 않습니다.');
  const lock = LockService.getScriptLock(); lock.waitLock(20000);
  try {
    const cache = CacheService.getScriptCache(), key = runId ? 'LIVE_' + String(runId).slice(0, 40) : '';
    if (key && cache.get(key)) return { saved: 0, already: true };
    const ids = {};
    const st = getStudentsSheet_().getDataRange().getValues();
    for (let i = 1; i < st.length; i++) ids[String(st[i][0]).trim()] = true;
    const now = new Date(), dateStr = formatDate_(now), timeStr = Utilities.formatDate(now, Session.getScriptTimeZone(), 'HH:mm');
    const dur = Math.round(Number(durSec) || 0), durCell = dur >= 10 && dur <= 600 ? dur : '';   // 7판: 시간으로 뛴 판만(목표 횟수·도전·릴레이는 비움)
    const out = [], skipped = [];
    rows.forEach(function (r) {
      const sid = String((r && r.id) || '').trim(), cnt = Math.round(Number(r && r.count));
      if (!ids[sid]) { skipped.push(sid); return; }
      if (!cnt || cnt < 1) return;
      if (cnt > 5000) { skipped.push(sid); return; }
      const bst = Math.max(0, Math.min(Math.round(Number(r && r.best) || 0), cnt));
      out.push([Utilities.getUuid(), now, sid, dateStr, cnt, 'approved', timeStr, type, 'camera', bst > 0 ? bst : '', durCell]);
    });
    if (out.length) {
      const sh = getRecordsSheet_();   // 시트를 열 때 빠진 Dur 열을 덧붙임
      sh.getRange(sh.getLastRow() + 1, 1, out.length, out[0].length).setValues(out);
    }
    if (key) cache.put(key, '1', 6 * 60 * 60);
    return { saved: out.length, skipped: skipped };
  } finally { lock.releaseLock(); }
}

/************ 나와의 대결 (7판) ************/
// 점프 Live: 이 길이(초)로 뛴 판의 학생별 최고 횟수 { 학생ID: 횟수 } — 판을 시작할 때 받아 두었다가 결과 창에서 비교
function getLiveBestsAdmin(token, durSec) {
  if (!checkAdminToken_(token)) throw new Error('권한이 없습니다. 관리자 비밀번호로 다시 로그인해 주세요.');
  const dur = Math.round(Number(durSec) || 0); if (!dur) return {};
  const v = getRecordsSheet_().getDataRange().getValues(), out = {};
  for (let i = 1; i < v.length; i++) {
    if (Number(v[i][10]) !== dur || String(v[i][5] || 'approved') === 'rejected') continue;
    const sid = String(v[i][2]).trim(), c = Number(v[i][4]) || 0;
    if (c > (out[sid] || 0)) out[sid] = c;
  }
  return out;
}
// 기록을 넣기 직전 그 학생의 하루 최고(오늘 빼고)·오늘 합계·한 번에 최고 연속 (거절된 기록은 빼고, 승인 대기는 넣음)
function studentMarks_(data, sid, dateStr) {
  const day = {}; let best = 0;
  for (let i = 1; i < data.length; i++) {
    if (String(data[i][2]).trim() !== sid || String(data[i][5] || 'approved') === 'rejected') continue;
    const d = formatDate_(data[i][3]); day[d] = (day[d] || 0) + (Number(data[i][4]) || 0);
    best = Math.max(best, Number(data[i][9]) || 0);
  }
  let dayMax = 0; Object.keys(day).forEach(function (d) { if (d !== dateStr && day[d] > dayMax) dayMax = day[d]; });
  return { dayMax: dayMax, today: day[dateStr] || 0, best: best };
}
// 넣은 뒤 알림: 하루 합계가 지난 어느 날보다 많아졌는지(전에 뛴 날이 있을 때만) · 한 번에 최고 연속을 넘었는지(전 기록이 있을 때만)
function studentPB_(m, cnt, bst) {
  const today = m.today + cnt, out = {};
  if (m.dayMax > 0 && today > m.dayMax) out.day = { today: today, prev: m.dayMax };
  if (bst > 0 && m.best > 0 && bst > m.best) out.best = { best: bst, prev: m.best };
  return out;
}

/************ 앱 설정 (승인 절차 등) ************/
function getAppSettingsPublic() {
  const p = PropertiesService.getScriptProperties();
  return {
    approvalOn: approvalOn_(),
    cameraEnabled: p.getProperty('CAMERA_ENABLED') === '1',
    dailyGoal: getDailyGoal_(),
    shell: SHELL_VERSION
  };
}
function setAppSettings(token, obj) {
  if (!checkAdminToken_(token)) throw new Error('권한이 없습니다.');
  obj = obj || {};
  const p = PropertiesService.getScriptProperties();
  if (obj.approvalOn !== undefined) p.setProperty('APPROVAL_ON', obj.approvalOn ? '1' : '0');
  return { ok: true, settings: getAppSettingsPublic() };
}
// 앞으로 화면에 새 설정이 생겨도 껍데기를 바꾸지 않도록 마련한 자유 저장칸 (JSON)
function extraRaw_() {
  try { return JSON.parse(PropertiesService.getScriptProperties().getProperty('EXTRA_SETTINGS') || '{}'); } catch (e) { return {}; }
}
// 누구나 읽는 설정: 전국 현황판 비밀 키(nat.key)는 빼고, 대신 클럽 공개 번호(nat.pid)만 (4판)
function getExtraSettings() {
  const x = extraRaw_();
  if (x.nat && typeof x.nat === 'object') {
    const n = Object.assign({}, x.nat);
    if (n.key) n.pid = natPid_(n.key);
    delete n.key;
    x.nat = n;
  }
  delete x.natHide;   // 14판: 보내지 않기로 고른 학생 표시는 관리자만
  return x;
}
// 관리자: 비밀 키까지 (참여 켜기·끄기, 한 달 다시 보내기, 상장 등)
function getExtraSettingsAdmin(token) {
  if (!checkAdminToken_(token)) throw new Error('권한이 없습니다.');
  return extraRaw_();
}
function setExtraSettings(token, patch) {
  if (!checkAdminToken_(token)) throw new Error('권한이 없습니다.');
  const cur = extraRaw_();
  patch = Object.assign({}, patch || {});
  // 이미 있는 비밀 키는 화면이 무엇을 보내든 그대로 둠 (키가 바뀌면 전국 현황판에서 다른 클럽이 되어 버려요)
  if (patch.nat && typeof patch.nat === 'object') {
    const n = Object.assign({}, patch.nat);
    delete n.pid;
    if (cur.nat && cur.nat.key) n.key = cur.nat.key;
    patch.nat = n;
  }
  Object.keys(patch).forEach(function (k) { if (patch[k] === null) delete cur[k]; else cur[k] = patch[k]; });
  const text = JSON.stringify(cur);
  if (text.length > 8000) return { ok: false, message: '저장할 설정이 너무 큽니다.' };
  PropertiesService.getScriptProperties().setProperty('EXTRA_SETTINGS', text);
  return { ok: true, settings: cur };
}
/************ 전국 현황판: 오늘 기록 보내기 (4판) ************
 * 학생 기기는 비밀 키를 모르니까, 기록을 저장한 뒤 이 함수를 부르면 껍데기가 오늘 승인된 기록을 모아 수집기로 보냄.
 * 클럽 밖으로 나가는 것: 가린 이름(김*늘)·학년·횟수·카메라 횟수·한 번에 최고 연속(5판)·등록 학생 수 (반·번호·실명·비밀번호는 안 나감) */
const DEFAULT_COLLECTOR_URL = 'https://script.google.com/macros/s/AKfycbzkkdCxYArIDczxtX2vePcoDqk7rqQM01IxwqARRhL2N5evhXDR7Sp8GRh1p31c3qhMew/exec';   // 클럽 리그 수집기 (클럽 현황판과 따로)
function natPid_(key) { return hashPw_('jr-school|' + key).slice(0, 10); }
function natMask_(n) {
  const c = Array.from(String(n == null ? '' : n).trim());
  if (c.length <= 1) return c.join('');
  if (c.length === 2) return c[0] + '*';
  return c[0] + new Array(c.length - 1).join('*') + c[c.length - 1];
}
// 수집기 주소: 화면 저장소의 national.json (6시간 저장), 못 읽으면 기본 주소
function natCollector_() {
  const cache = CacheService.getScriptCache();
  const hit = cache.get('nat_collector');
  if (hit) return hit;
  let url = DEFAULT_COLLECTOR_URL;
  try {
    const j = JSON.parse(UrlFetchApp.fetch(APP_URL + 'national.json', { muteHttpExceptions: true }).getContentText() || '{}');
    if (j && /^https:\/\/script\.google\.com\//.test(String(j.collector || ''))) url = String(j.collector);
  } catch (e) {}
  cache.put('nat_collector', url, 21600);
  return url;
}
// 11판: 명단에서 빠진 학생 — 학년 칸이 '졸업2026' · '전학2026' (기록은 클럽 합계에 그대로)
function isLeftRow_(r) { return /^(졸업|전학)/.test(String(r[1] == null ? '' : r[1]).trim()); }
// 선생님 줄: 0번 (담임 5-1-0, 전담 0-0-0 · 0-0-1 …)
function isTeacherRow_(r) {
  const t = function (v) { return String(v == null ? '' : v).trim(); };
  return t(r[3]) === '0' || (t(r[1]) === '0' && t(r[2]) === '0') || t(r[1]) === '선생님';
}
// 14판: '보내지 않기'로 고른 학생 (EXTRA_SETTINGS.natHide = 학생 번호를 섞은 글자들). 화면의 NAT.hideId 와 같은 계산
function natHideId_(sid) { return hashPw_('jr-nathide|' + sid).slice(0, 10); }
function natReportToday(app) {
  const x = extraRaw_(), c = x.nat || {}, hide = {}, hideKeys = [];
  (Array.isArray(x.natHide) ? x.natHide : []).forEach(function (h) { hide[h] = 1; });
  if (!c.on || !c.key) return { skipped: 'off' };
  if (!approvalOn_()) return { skipped: 'approval' };   // 승인 절차가 켜진 클럽만 (학생이 마구 넣은 숫자가 바로 순위에 오르지 않게)
  const self = String(ScriptApp.getService().getUrl() || ''), m = self.match(/\/s\/([A-Za-z0-9_-]{20,})\//);
  if (c.shell && c.shell !== (m ? m[1] : self)) return { skipped: 'moved' };   // 복사한 시트면 보내지 않음
  const lock = LockService.getScriptLock();
  if (!lock.tryLock(15000)) return { skipped: 'busy' };
  try {
    const st = getStudentsSheet_().getDataRange().getValues();
    const rc = getRecordsSheet_().getDataRange().getValues();
    const today = formatDate_(new Date()), per = {};
    for (let i = 1; i < rc.length; i++) {
      if ((rc[i][5] || 'approved') !== 'approved' || formatDate_(rc[i][3]) !== today) continue;
      const sid = String(rc[i][2]).trim(), n = Number(rc[i][4]) || 0;
      const v = per[sid] || (per[sid] = [0, 0, 0]);
      v[0] += n; if (String(rc[i][8] || '') === 'camera') v[1] += n;
      v[2] = Math.max(v[2], Number(rc[i][9]) || 0);   // 5판: 그날 한 번에 최고 연속
    }
    const rows = [], byGrade = {};
    let kids = 0;
    for (let i = 1; i < st.length; i++) {
      const sid = String(st[i][0]).trim(), g = String(st[i][1] == null ? '' : st[i][1]).trim(), t = isTeacherRow_(st[i]), left = isLeftRow_(st[i]);
      if (hide[natHideId_(sid)]) { hideKeys.push(hashPw_('jr-student|' + c.key + '|' + sid).slice(0, 10)); continue; }   // 14판: 등록 학생 수에서도 뺌
      if (!t && !left) { kids++; if (g) byGrade[g] = (byGrade[g] || 0) + 1; }   // 10판: 선생님(0번) · 11판: 졸업·전학 학생은 등록 학생 수에 넣지 않음
      const v = per[sid];
      if (v && v[0] > 0) rows.push([hashPw_('jr-student|' + c.key + '|' + sid).slice(0, 10), natMask_(st[i][4]), t ? '선생님' : left ? '' : g, v[0], Math.min(v[1], v[0]), Math.min(v[2], v[0])]);
    }
    if (!rows.length) return { skipped: 'empty' };
    const payload = {
      key: c.key, name: c.showName ? (c.name || '') : '', showName: !!c.showName, schoolName: c.name || '',
      registered: kids, registeredByGrade: byGrade, app: String(app || '').slice(0, 20),
      hide: hideKeys, days: [{ date: today, students: rows }]
    };
    const colUrl = natCollector_();
    if (!colUrl) return { skipped: 'nocollector' };   // 클럽 리그 수집기가 아직 없음
    const res = UrlFetchApp.fetch(colUrl, { method: 'post', contentType: 'text/plain;charset=utf-8', payload: JSON.stringify({ fn: 'report', args: [payload] }), muteHttpExceptions: true, followRedirects: true });
    const j = JSON.parse(res.getContentText() || '{}');
    if (!j.ok) throw new Error(j.error || '전국 현황판 응답 오류');
    return { ok: true, students: rows.length };
  } finally {
    lock.releaseLock();
  }
}

// 화면에서 새 통계·기능을 직접 계산할 수 있게 전체 자료를 내려줌 (관리자만, 비밀번호 제외)
function getAllDataAdmin(token) {
  if (!checkAdminToken_(token)) throw new Error('권한이 없습니다.');
  const st = getStudentsSheet_().getDataRange().getValues();
  const students = [];
  for (let i = 1; i < st.length; i++) students.push({ id: String(st[i][0]).trim(), grade: st[i][1], cls: st[i][2], number: st[i][3], name: st[i][4], order: st[i][6] });
  const rc = getRecordsSheet_().getDataRange().getValues();
  const records = [];
  for (let i = 1; i < rc.length; i++) records.push({ recordId: rc[i][0], studentId: String(rc[i][2]).trim(), date: formatDate_(rc[i][3]), count: Number(rc[i][4]) || 0, status: rc[i][5] || 'approved', time: formatTime_(rc[i][6]), type: typeLabel_(rc[i][7]), source: String(rc[i][8] || ''), best: Number(rc[i][9]) || 0 });
  return { students: students, records: records };
}
// 승인 절차: 한 번도 정한 적이 없으면 새 클럽(기록 없음)는 켜짐, 이미 쓰던 클럽(기록 있음)는 예전처럼 꺼짐으로 정해 둔다
function approvalOn_() {
  const p = PropertiesService.getScriptProperties();
  let v = p.getProperty('APPROVAL_ON');
  if (v !== '1' && v !== '0') {
    const sh = getSS_().getSheetByName(SHEET_RECORDS);
    v = (sh && sh.getLastRow() > 1) ? '0' : '1';
    p.setProperty('APPROVAL_ON', v);
  }
  return v === '1';
}

/************ 유틸 ************/
function hashPw_(pw) {
  const raw = Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, String(pw), Utilities.Charset.UTF_8);
  return raw.map(b => ((b < 0 ? b + 256 : b).toString(16).padStart(2, '0'))).join('');
}

function getSS_() {
  return SpreadsheetApp.getActiveSpreadsheet();
}

function getStudentsSheet_() {
  const ss = getSS_();
  let sh = ss.getSheetByName(SHEET_STUDENTS);
  if (!sh) {
    sh = ss.insertSheet(SHEET_STUDENTS);
    sh.appendRow(['ID', 'Grade', 'Class', 'Number', 'Name', 'PasswordHash', 'SortOrder']);
  }
  return sh;
}

const RECORDS_HEADER_ = ['RecordID', 'Timestamp', 'StudentID', 'Date', 'Count', 'Status', 'Time', 'Type', 'Source', 'Best', 'Dur'];   // Dur(7판): 점프 Live 한 판 길이(초) — 같은 길이 판끼리 '내 최고' 비교   // Best(5판): 한 번에 최고 연속 — 스마트 줄넘기·카메라 판정기로 잰 기록만
// Source 열: 'camera' = 카메라 판정기(줄넘기 판정기)가 자동으로 넣은 기록, 비어 있으면 직접 입력

/************ 줄넘기 종류 설정 (관리자 메뉴에서 변경) ************/
const DEFAULT_JUMP_TYPES = ['모아뛰기', '엇갈아뛰기', '이중뛰기', '십자뛰기'];
const NO_TYPE_LABEL = '(종류 없음)'; // 종류 기능이 생기기 전에 입력된 기록을 표시할 때 쓰는 이름

function getJumpTypes_() {
  const raw = PropertiesService.getScriptProperties().getProperty('JUMP_TYPES');
  if (!raw) return DEFAULT_JUMP_TYPES.slice();
  try {
    const arr = JSON.parse(raw);
    if (Array.isArray(arr) && arr.length > 0) return arr.map(String);
  } catch (e) {}
  return DEFAULT_JUMP_TYPES.slice();
}

// 메인 화면 입력 폼·그래프에서 사용 (누구나 조회 가능)
function getJumpTypes() {
  return getJumpTypes_();
}

// 관리자 메뉴에서 종류 목록을 통째로 저장. 빈 줄·중복은 자동 제거, 최대 20개.
function setJumpTypes(token, list) {
  if (!checkAdminToken_(token)) throw new Error('권한이 없습니다.');
  const cleaned = [];
  (list || []).forEach(function (t) {
    const name = String(t || '').trim();
    if (!name || cleaned.indexOf(name) !== -1) return;
    if (name === NO_TYPE_LABEL) return;
    cleaned.push(name);
  });
  if (cleaned.length === 0) return { ok: false, message: '종류를 한 개 이상 입력하세요.' };
  if (cleaned.length > 20) return { ok: false, message: '종류는 최대 20개까지 설정할 수 있습니다.' };
  PropertiesService.getScriptProperties().setProperty('JUMP_TYPES', JSON.stringify(cleaned));
  return { ok: true, types: cleaned };
}

// 시트에서 읽은 Type 셀 값을 화면용 이름으로 (비어 있으면 "(종류 없음)")
function typeLabel_(val) {
  const s = (val === null || val === undefined) ? '' : String(val).trim();
  return s || NO_TYPE_LABEL;
}

function getRecordsSheet_() {
  const ss = getSS_();
  let sh = ss.getSheetByName(SHEET_RECORDS);
  if (!sh) {
    sh = ss.insertSheet(SHEET_RECORDS);
    sh.appendRow(RECORDS_HEADER_);
    return sh;
  }
  ensureRecordsSchema_(sh);
  return sh;
}

// Records 시트가 예전 버전(예: RecordID/Status/Time 열이 없던 시절)에 만들어졌더라도
// 시트를 열 때마다 자동으로 최신 구조(RecordID, Timestamp, StudentID, Date, Count, Status, Time)로
// 맞춰줍니다. 그래서 더 이상 migrateRecordsSheet()를 손으로 실행할 필요가 없습니다.
function ensureRecordsSchema_(sh) {
  const width = sh.getLastColumn();
  const lastRow = sh.getLastRow();
  if (width === 0 || lastRow === 0) return;

  const header = sh.getRange(1, 1, 1, width).getValues()[0];
  if (header.indexOf('RecordID') !== -1) {
    // 이미 정상 구조. 빠진 열(Time, Type 등)만 뒤에 덧붙인다.
    appendMissingRecordColumns_(sh);
    return;
  }

  // 헤더에 RecordID가 없다. 다만 예전 버전 코드가 이미 [.., Status, Time]까지
  // 7칸을 채워 넣은 상태일 수 있으므로(헤더 이름표만 옛날 것), 실제 데이터를 보고 판단한다.
  let looksAlreadyNewSchema = false;
  if (lastRow >= 2 && width >= 6) {
    const sampleStatus = String(sh.getRange(2, 6).getValue()).trim(); // F열(6번째 칸)
    if (['approved', 'pending', 'rejected'].indexOf(sampleStatus) !== -1) {
      looksAlreadyNewSchema = true;
    }
  }

  if (looksAlreadyNewSchema) {
    // 열을 밀지 않고, 헤더 이름표만 최신 구조에 맞게 다시 씌운다.
    const fixedHeader = RECORDS_HEADER_.slice(0, width);
    sh.getRange(1, 1, 1, fixedHeader.length).setValues([fixedHeader]);
    for (let r = 2; r <= lastRow; r++) {
      const cell = sh.getRange(r, 1);
      if (!cell.getValue()) cell.setValue(Utilities.getUuid());
    }
    appendMissingRecordColumns_(sh);
    return;
  }

  // 진짜 예전(4~6열) 구조: RecordID를 맨 앞에 끼워 넣어 나머지 열을 오른쪽으로 민다.
  sh.insertColumnBefore(1);
  sh.getRange(1, 1).setValue('RecordID');
  for (let r = 2; r <= lastRow; r++) {
    const cell = sh.getRange(r, 1);
    if (!cell.getValue()) cell.setValue(Utilities.getUuid());
  }
  let header2 = sh.getRange(1, 1, 1, sh.getLastColumn()).getValues()[0];
  if (header2.indexOf('Status') === -1) {
    const lastCol = sh.getLastColumn();
    sh.getRange(1, lastCol + 1).setValue('Status');
    for (let r = 2; r <= lastRow; r++) {
      sh.getRange(r, lastCol + 1).setValue('approved'); // 기존 기록은 이미 승인된 것으로 간주
    }
  }
  appendMissingRecordColumns_(sh); // Time, Type 등 (기존 기록은 비워둠)
}

// RECORDS_HEADER_에는 있는데 시트 헤더에 없는 열을 맨 뒤에 순서대로 덧붙인다.
function appendMissingRecordColumns_(sh) {
  const width = sh.getLastColumn();
  const header = width > 0 ? sh.getRange(1, 1, 1, width).getValues()[0].map(function (h) { return String(h).trim(); }) : [];
  let nextCol = width + 1;
  RECORDS_HEADER_.forEach(function (name) {
    if (header.indexOf(name) === -1) {
      sh.getRange(1, nextCol).setValue(name);
      nextCol++;
    }
  });
}

// 편집기에서 직접 선택해 "실행"하면, 승인 대기 목록이 왜 안 보이는지 진단하는 데 도움이 되는
// 정보를 실행 로그(보기 → 실행 기록 또는 로그)에 남겨줍니다. 웹앱 배포와 무관하게 동작하므로,
// 웹 화면에는 안 보이는데 시트에는 데이터가 있을 때 원인을 좁히는 용도입니다.
function debugPendingRecords() {
  const sh = getRecordsSheet_();
  const records = sh.getDataRange().getValues();
  const header = records[0];
  let pendingCount = 0;
  for (let i = 1; i < records.length; i++) {
    if ((records[i][5] || 'approved') === 'pending') pendingCount++;
  }
  Logger.log('헤더: ' + JSON.stringify(header));
  Logger.log('전체 기록 행 수: ' + (records.length - 1));
  Logger.log('상태가 pending으로 집계된 행 수: ' + pendingCount);
  if (records.length > 1) Logger.log('첫 번째 데이터 행 원본: ' + JSON.stringify(records[1]));
  return { totalRows: records.length - 1, pendingCount: pendingCount };
}

// 학생 명단은 그대로 두고, 입력된 기록(승인/대기/거절 전부)만 모두 삭제합니다.
// 관리자 메뉴의 "기록 초기화" 버튼에서 호출됩니다. 되돌릴 수 없으니 주의하세요.
function resetAllRecords(token) {
  if (!checkAdminToken_(token)) throw new Error('권한이 없습니다.');
  const sh = getRecordsSheet_();
  const lastRow = sh.getLastRow();
  if (lastRow > 1) {
    sh.deleteRows(2, lastRow - 1);
  }
  return { ok: true };
}

// ⚠️ 기존에 이미 학생을 등록해두신 경우, Apps Script 편집기에서 이 함수를 딱 한 번 실행하세요.
// (학생 번호/순번 기능을 쓰기 위해 시트 구조를 ID·학년·반·번호·이름·비밀번호·순서 로 맞춰줍니다)
function migrateStudentsSheet() {
  const sh = getStudentsSheet_();
  let header = sh.getRange(1, 1, 1, sh.getLastColumn()).getValues()[0];

  if (header.indexOf('Number') === -1) {
    sh.insertColumnBefore(4); // 기존 4번째 열(Name) 앞에 삽입
    sh.getRange(1, 4).setValue('Number');
    header = sh.getRange(1, 1, 1, sh.getLastColumn()).getValues()[0];
  }
  if (header.indexOf('SortOrder') === -1) {
    const lastCol = sh.getLastColumn();
    sh.getRange(1, lastCol + 1).setValue('SortOrder');
    const lastRow = sh.getLastRow();
    for (let r = 2; r <= lastRow; r++) {
      sh.getRange(r, lastCol + 1).setValue(r - 1);
    }
  }
  return { ok: true, message: '마이그레이션 완료' };
}

// (참고용) Records 시트는 이제 getRecordsSheet_()가 열 때마다 자동으로 구조를 맞춰주므로
// 이 함수를 직접 실행하지 않으셔도 됩니다. 예전 안내를 보고 오신 분들을 위해 남겨둡니다.
function migrateRecordsSheet() {
  ensureRecordsSchema_(getRecordsSheet_());
  return { ok: true, message: '마이그레이션 완료 (이제는 자동으로 처리됩니다)' };
}

/************ 관리자 인증 ************/
const DEFAULT_ADMIN_PASSWORD = '1234'; // 아직 한 번도 설정한 적 없을 때 쓰는 초기 비밀번호

// (선택) Apps Script 편집기에서 직접 비밀번호를 정하고 싶을 때만 사용하세요.
// 예: setAdminPassword("내가정할비밀번호");
// 관리자 메뉴 화면에서도 로그인 후 바로 바꿀 수 있습니다.
function setAdminPassword(password) {
  PropertiesService.getScriptProperties().setProperty('ADMIN_HASH', hashPw_(password));
}

// (참고) 예전 방식. 이제는 관리자 메뉴의 "오늘의 한마디 (AI)" 카드에서 키를 넣을 수 있습니다.
function setGeminiApiKey(key) {
  PropertiesService.getScriptProperties().setProperty('GEMINI_KEY', key);
}

function getAdminHash_() {
  const saved = PropertiesService.getScriptProperties().getProperty('ADMIN_HASH');
  return saved || hashPw_(DEFAULT_ADMIN_PASSWORD);
}

function verifyAdminPassword(password) {
  if (hashPw_(password) !== getAdminHash_()) {
    return { ok: false, message: '비밀번호가 올바르지 않습니다.' };
  }
  const token = Utilities.getUuid();
  CacheService.getScriptCache().put('ADMIN_' + token, '1', 21600);   // 캐시는 6시간이 최대 — 그 뒤는 아래 속성으로 확인
  const props = PropertiesService.getScriptProperties(), now = Date.now(), all = props.getProperties();
  Object.keys(all).forEach(function (k) { if (k.indexOf('AT_') === 0 && +all[k] < now) props.deleteProperty(k); });   // 지난 토큰 정리
  props.setProperty('AT_' + token, String(now + TOKEN_TTL_SEC * 1000));
  return { ok: true, token: token };
}

// 관리자 메뉴 화면에서 로그인한 상태로 비밀번호를 바꿀 때 사용
function changeAdminPassword(token, newPassword) {
  if (!checkAdminToken_(token)) throw new Error('권한이 없습니다.');
  const pw = String(newPassword || '').trim();
  if (pw.length < 4) return { ok: false, message: '비밀번호는 4자 이상 입력하세요.' };
  PropertiesService.getScriptProperties().setProperty('ADMIN_HASH', hashPw_(pw));
  return { ok: true };
}

function checkAdminToken_(token) {
  if (!token) return false;
  const cache = CacheService.getScriptCache();
  if (cache.get('ADMIN_' + token)) return true;
  const exp = +(PropertiesService.getScriptProperties().getProperty('AT_' + token) || 0);   // 6시간이 지나 캐시에서 빠졌으면 하루 기한으로 확인
  if (exp > Date.now()) { cache.put('ADMIN_' + token, '1', Math.max(1, Math.min(21600, Math.floor((exp - Date.now()) / 1000)))); return true; }
  return false;
}

/************ 학생 관리 (관리자 전용) ************/
function getAllStudents(token) {
  if (!checkAdminToken_(token)) throw new Error('권한이 없습니다.');
  const data = getStudentsSheet_().getDataRange().getValues();
  const list = [];
  for (let i = 1; i < data.length; i++) {
    list.push({
      id: data[i][0], grade: data[i][1], cls: data[i][2],
      number: data[i][3], name: data[i][4],
      order: (data[i][6] === '' || data[i][6] == null) ? 9999 + i : Number(data[i][6])
    });
  }
  list.sort((a, b) => a.order - b.order);
  return list;
}

function addStudent(token, grade, cls, number, name, password) {
  if (!checkAdminToken_(token)) throw new Error('권한이 없습니다.');
  const sh = getStudentsSheet_();
  const data = sh.getDataRange().getValues();
  let maxOrder = 0;
  for (let i = 1; i < data.length; i++) {
    const o = Number(data[i][6]) || 0;
    if (o > maxOrder) maxOrder = o;
  }
  const id = Utilities.getUuid();
  sh.appendRow([id, grade, cls, number, name, hashPw_(password), maxOrder + 1]);
  return { ok: true, id: id };
}

// 여러 학생을 한 번에 등록합니다. rows는 {grade, cls, number, name} 객체 배열입니다.
// 비밀번호는 모두 기본값(1234)으로 설정되며, 필요하면 학생 목록에서 개별적으로 바꿀 수 있습니다.
function addStudentsBulk(token, rows) {
  if (!checkAdminToken_(token)) throw new Error('권한이 없습니다.');
  const sh = getStudentsSheet_();
  const data = sh.getDataRange().getValues();
  let maxOrder = 0;
  for (let i = 1; i < data.length; i++) {
    const o = Number(data[i][6]) || 0;
    if (o > maxOrder) maxOrder = o;
  }
  const defaultHash = hashPw_('1234');
  // 이미 등록된 학생(학년·반·번호·이름 동일)은 건너뛴다
  const existing = {};
  for (let i = 1; i < data.length; i++) {
    existing[[data[i][1], data[i][2], data[i][3], data[i][4]].map(function (v) { return String(v).trim(); }).join('|')] = true;
  }
  const newRows = [];
  let skipped = 0, duplicates = 0;
  (rows || []).forEach(function (r) {
    const name = String((r && r.name) || '').trim();
    if (!name) { skipped++; return; }
    const grade = String((r && r.grade) || '').trim();
    const cls = String((r && r.cls) || '').trim();
    const number = String((r && r.number) || '').trim();
    const key = [grade, cls, number, name].join('|');
    if (existing[key]) { duplicates++; return; }
    existing[key] = true;
    const pw = String((r && r.password) || '').trim();
    maxOrder++;
    newRows.push([Utilities.getUuid(), grade, cls, number, name, pw.length >= 4 ? hashPw_(pw) : defaultHash, maxOrder]);
  });
  if (newRows.length > 0) {
    sh.getRange(sh.getLastRow() + 1, 1, newRows.length, newRows[0].length).setValues(newRows);
  }
  return { ok: true, added: newRows.length, skipped: skipped, duplicates: duplicates };
}

function updateStudent(token, id, grade, cls, number, name, password) {
  if (!checkAdminToken_(token)) throw new Error('권한이 없습니다.');
  const sh = getStudentsSheet_();
  const data = sh.getDataRange().getValues();
  for (let i = 1; i < data.length; i++) {
    if (data[i][0] === id) {
      sh.getRange(i + 1, 2).setValue(grade);
      sh.getRange(i + 1, 3).setValue(cls);
      sh.getRange(i + 1, 4).setValue(number);
      sh.getRange(i + 1, 5).setValue(name);
      if (password) sh.getRange(i + 1, 6).setValue(hashPw_(password));
      return { ok: true };
    }
  }
  return { ok: false, message: '학생을 찾을 수 없습니다.' };
}

// 11판: 진급·졸업·전학을 한 번에 — list: [{id, grade, cls, number}] (이름·비밀번호·기록은 그대로)
function updateStudentsBulk(token, list) {
  if (!checkAdminToken_(token)) throw new Error('권한이 없습니다.');
  const sh = getStudentsSheet_();
  const data = sh.getDataRange().getValues();
  const want = {};
  (list || []).forEach(function (x) { if (x && x.id != null) want[String(x.id).trim()] = x; });
  let n = 0;
  for (let i = 1; i < data.length; i++) {
    const x = want[String(data[i][0]).trim()];
    if (!x) continue;
    data[i][1] = x.grade; data[i][2] = x.cls; data[i][3] = x.number; n++;
  }
  if (n && data.length > 1) sh.getRange(2, 2, data.length - 1, 3).setValues(data.slice(1).map(function (r) { return [r[1], r[2], r[3]]; }));
  return { ok: true, updated: n };
}

// 드래그로 변경한 순서를 저장 (orderedIds: 위에서부터 아래 순서의 학생 ID 배열)
function updateStudentOrder(token, orderedIds) {
  if (!checkAdminToken_(token)) throw new Error('권한이 없습니다.');
  const sh = getStudentsSheet_();
  const data = sh.getDataRange().getValues();
  const idToRow = {};
  for (let i = 1; i < data.length; i++) idToRow[data[i][0]] = i + 1;
  orderedIds.forEach((id, idx) => {
    const row = idToRow[id];
    if (row) sh.getRange(row, 7).setValue(idx + 1);
  });
  return { ok: true };
}

function deleteStudent(token, id) {
  if (!checkAdminToken_(token)) throw new Error('권한이 없습니다.');
  const sid = String(id).trim();
  const sh = getStudentsSheet_();
  const data = sh.getDataRange().getValues();
  for (let i = 1; i < data.length; i++) {
    if (String(data[i][0]).trim() === sid) { sh.deleteRow(i + 1); break; }
  }
  // 그 학생의 기록도 함께 지움 (StudentID 는 Records 의 3번째 칸)
  deleteRowsWhere_(getRecordsSheet_(), function (r) { return String(r[2]).trim() === sid; });
  // 급수 인증 기록도 함께 지움 (3판)
  const lsh = getSS_().getSheetByName(SHEET_LEVELS);
  if (lsh) deleteRowsWhere_(lsh, function (r) { return String(r[0]).trim() === sid; });
  return { ok: true };
}

// 조건에 맞는 줄을 아래에서부터, 이어진 줄끼리 묶어서 지운다 (한 줄씩 지우는 것보다 빠름). 첫 줄(머리줄)은 건드리지 않음
function deleteRowsWhere_(sh, pred) {
  const v = sh.getDataRange().getValues();
  let removed = 0, end = -1;
  for (let i = v.length - 1; i >= 0; i--) {
    const hit = i >= 1 && pred(v[i]);
    if (hit && end < 0) end = i;
    if (!hit && end >= 0) { sh.deleteRows(i + 2, end - i); removed += end - i; end = -1; }
  }
  return removed;
}

/************ 입력 폼용 학생 목록 (누구나 조회 가능, 비밀번호 제외) ************/
function getAllStudentsPublic() {
  const data = getStudentsSheet_().getDataRange().getValues();
  const list = [];
  for (let i = 1; i < data.length; i++) {
    list.push({
      id: data[i][0], grade: data[i][1], cls: data[i][2],
      number: data[i][3], name: data[i][4],
      order: (data[i][6] === '' || data[i][6] == null) ? 9999 + i : Number(data[i][6])
    });
  }
  list.sort((a, b) => a.order - b.order);
  return list;
}

/************ 메인 화면 데이터 ************/
// 반환: { types: [그래프에 표시할 종류 이름들], list: [{id, name, grade, cls, total, byType: {종류: 합계}}] }
// types에는 관리자가 설정한 종류가 순서대로 들어가고, 종류 없이 입력된 옛 기록이 있으면 "(종류 없음)"이 마지막에 붙습니다.
function getStudentsSummary() {
  const students = getStudentsSheet_().getDataRange().getValues();
  const records = getRecordsSheet_().getDataRange().getValues();
  const totals = {};
  const byType = {};
  const seenTypes = {};
  for (let i = 1; i < records.length; i++) {
    const status = records[i][5] || 'approved'; // 구버전 데이터 호환
    if (status !== 'approved') continue;
    const sid = String(records[i][2]).trim();
    const cnt = Number(records[i][4]) || 0;
    const type = typeLabel_(records[i][7]);
    totals[sid] = (totals[sid] || 0) + cnt;
    if (!byType[sid]) byType[sid] = {};
    byType[sid][type] = (byType[sid][type] || 0) + cnt;
    seenTypes[type] = true;
  }
  const result = [];
  for (let i = 1; i < students.length; i++) {
    const id = String(students[i][0]).trim();
    if (totals[id]) {
      result.push({ id, name: students[i][4], grade: students[i][1], cls: students[i][2], number: students[i][3], total: totals[id], byType: byType[id] || {} });   // 10판: 번호(0번 = 선생님)
    }
  }
  result.sort((a, b) => b.total - a.total);

  const types = getJumpTypes_();
  Object.keys(seenTypes).forEach(function (t) {
    if (types.indexOf(t) === -1) types.push(t); // 설정 목록에서 빠진(이름이 바뀐) 종류나 "(종류 없음)"도 그래프에는 보이게
  });
  return { types: types, list: result };
}

// 화면(StudentPage)에서 "학생 정보를 찾을 수 없습니다"가 뜰 때 원인을 바로 확인하기 위한 진단 함수
function debugStudentLookup(id) {
  const students = getStudentsSheet_().getDataRange().getValues();
  const target = String(id).trim();
  const ids = [];
  for (let i = 1; i < students.length; i++) {
    ids.push(String(students[i][0]).trim());
  }
  let actualFnResult = null;
  let actualFnError = null;
  try {
    actualFnResult = getStudentInfo(id);
  } catch (err) {
    actualFnError = String(err);
  }
  return {
    requestedId: target,
    totalStudents: ids.length,
    idsSample: ids.slice(0, 5),
    manualMatchFound: ids.indexOf(target) !== -1,
    getStudentInfoResult: actualFnResult,
    getStudentInfoError: actualFnError
  };
}

/************ 개별 학생 데이터 ************/
function getStudentInfo(id) {
  const students = getStudentsSheet_().getDataRange().getValues();
  const target = String(id).trim();
  for (let i = 1; i < students.length; i++) {
    if (String(students[i][0]).trim() === target) {
      return { id, grade: students[i][1], cls: students[i][2], number: students[i][3], name: students[i][4] };
    }
  }
  return null;
}

function formatDate_(val) {
  if (val instanceof Date) {
    return Utilities.formatDate(val, Session.getScriptTimeZone(), 'yyyy-MM-dd');
  }
  return String(val);
}

// "10:42" 같은 시간 문자열을 시트에 저장하면 구글 시트가 자동으로 시간(Date) 타입으로
// 바꿔버리는 경우가 있어서, 다시 읽을 때 이상한 날짜값이 되지 않도록 방어합니다.
function formatTime_(val) {
  if (val instanceof Date) {
    return Utilities.formatDate(val, Session.getScriptTimeZone(), 'HH:mm');
  }
  return val ? String(val) : '';
}

function getStudentDetailAuthed(id, password) {
  try {
    const students = getStudentsSheet_().getDataRange().getValues();
    const target = String(id).trim();
    let row = null;
    for (let i = 1; i < students.length; i++) {
      if (String(students[i][0]).trim() === target) { row = students[i]; break; }
    }
    if (!row) {
      const ids = [];
      for (let i = 1; i < students.length; i++) ids.push(String(students[i][0]).trim());
      return {
        notFound: true,
        requestedId: target,
        totalStudents: ids.length,
        idsSample: ids.slice(0, 5)
      };
    }
    if (hashPw_(password) !== row[5]) {
      return { wrongPassword: true, message: '비밀번호가 올바르지 않습니다.' };
    }
    const info = { id: target, grade: row[1], cls: row[2], number: row[3], name: row[4] };
    const records = getRecordsSheet_().getDataRange().getValues();
    const list = [];
    for (let i = 1; i < records.length; i++) {
      if (String(records[i][2]).trim() === target) {
        list.push({
          date: formatDate_(records[i][3]),
          count: Number(records[i][4]) || 0,
          status: records[i][5] || 'approved',
          time: formatTime_(records[i][6]),
          type: typeLabel_(records[i][7]),
          source: String(records[i][8] || '')
        });
      }
    }
    list.sort((a, b) => new Date(a.date) - new Date(b.date));
    let cum = 0;
    const daily = list.map(r => {
      if (r.status === 'approved') cum += r.count;
      return { date: r.date, count: r.count, status: r.status, time: r.time, type: r.type, source: r.source, cumulative: cum };
    });
    return { info: info, daily: daily, types: getJumpTypes_(), pet: petOf_(target) };
  } catch (err) {
    return { serverError: true, message: String(err), stack: (err && err.stack) ? String(err.stack) : '' };
  }
}

/************ 동물 키우기 (12판): 학생이 고른 동물 차례를 기억 ************
 * 고른 차례만 숫자로 적어 둠 — 0 강아지 · 1 고양이 · 2 공룡 · 3 고슴도치 · 4 수달. 예: '20' = 공룡을 다 키우고 지금은 강아지
 * 자란 정도는 기록에서 계산하므로 저장하지 않음. 스크립트 속성 JR_PETS_0~7 에 학생 번호별로 나눠 담음 (속성 하나에 9KB 까지라서) */
function petBucket_(id) { let h = 0; const s = String(id); for (let i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) % 8; return 'JR_PETS_' + h; }
function petRead_(key) { try { return JSON.parse(PropertiesService.getScriptProperties().getProperty(key) || '{}') || {}; } catch (e) { return {}; } }
function petOf_(id) { return String(petRead_(petBucket_(id))[String(id).trim()] || ''); }
// 비밀번호와 값 확인 → { pet } 또는 { error }
function petCheck_(id, password, order) {
  const target = String(id).trim(), o = String(order == null ? '' : order);
  if (!/^[0-4]{0,5}$/.test(o) || o.split('').some(function (ch, i, a) { return a.indexOf(ch) !== i; })) return { error: '동물 값이 올바르지 않습니다.' };
  const students = getStudentsSheet_().getDataRange().getValues();
  for (let i = 1; i < students.length; i++) {
    if (String(students[i][0]).trim() !== target) continue;
    if (hashPw_(password) !== students[i][5]) return { error: '비밀번호가 올바르지 않습니다.' };
    return { id: target, pet: o };
  }
  return { error: '학생을 찾지 못했습니다.' };
}
function setStudentPet(id, password, order) {
  const v = petCheck_(id, password, order);
  if (v.error) return { ok: false, message: v.error };
  const lock = LockService.getScriptLock(); lock.waitLock(20000);
  try {
    const key = petBucket_(v.id), m = petRead_(key);
    if (v.pet) m[v.id] = v.pet; else delete m[v.id];
    PropertiesService.getScriptProperties().setProperty(key, JSON.stringify(m));
  } finally { lock.releaseLock(); }
  return { ok: true, pet: v.pet };
}
// 점프 Live 레이싱 등에서 씀: { 학생 번호: '20', … } (동물 차례뿐이라 누구나 읽어도 됨)
function getPetsPublic() {
  const out = {};
  for (let b = 0; b < 8; b++) { const m = petRead_('JR_PETS_' + b); Object.keys(m).forEach(function (k) { out[k] = String(m[k]); }); }
  return out;
}

/************ 기록 입력 (비밀번호 없이, 승인 대기로 저장) ************/
// best(5판): 스마트 줄넘기("내 줄넘기로 뛰기")가 잰 한 번에 최고 연속. 손으로 넣는 기록은 비워 둠
function addRecord(id, dateStr, count, timeStr, typeStr, best) {
  const students = getStudentsSheet_().getDataRange().getValues();
  const target = String(id).trim();
  let found = false;
  for (let i = 1; i < students.length; i++) {
    if (String(students[i][0]).trim() === target) { found = true; break; }
  }
  if (!found) return { ok: false, message: '학생 정보를 찾을 수 없습니다.' };

  const cnt = Number(count);
  if (!cnt || cnt < 0) return { ok: false, message: '올바른 횟수를 입력하세요.' };
  const time = timeStr ? String(timeStr).trim() : '';
  const type = typeStr ? String(typeStr).trim() : '';
  if (!type) return { ok: false, message: '줄넘기 종류를 선택하세요.' };

  // v2: 입력할 때마다 한 줄씩 쌓는다 (그날 여러 번 뛰면 모두 더해짐). 승인 절차를 켰으면 한 건씩 승인 대기.
  if (cnt > 5000) return { ok: false, message: '한 번에 5000회까지만 입력할 수 있어요.' };
  const bst = Math.min(Math.round(Number(best) || 0), Math.round(cnt));
  const rsh = getRecordsSheet_(), marks = studentMarks_(rsh.getDataRange().getValues(), target, String(dateStr).trim());   // 7판: 하루 최고·연속 최고 갱신 알림
  // 9판: 스마트 줄넘기가 센 기록(bst > 0)은 카메라 기록처럼 기본으로 바로 승인. 손으로 넣은 기록은 그대로 승인 대기
  const wait = approvalOn_() && !(bst > 0 && getCameraSettings_().autoApprove);
  rsh.appendRow([Utilities.getUuid(), new Date(), target, String(dateStr).trim(), Math.round(cnt), wait ? 'pending' : 'approved', time, type, bst > 0 ? 'rope' : '', bst > 0 ? bst : '']);
  return { ok: true, approval: wait, pb: studentPB_(marks, Math.round(cnt), bst), message: wait ? '입력되었습니다! 선생님 승인 후 그래프에 반영됩니다.' : '저장되었습니다! 그래프에 바로 반영됩니다.' };
}

// 누구나 볼 수 있는 승인 대기 목록 (학생이 자기 입력이 잘 접수됐는지 확인하는 용도)
// 오늘 승인된 기록만 학생별로 합산 (많이 뛴 순). 목표 달성 인원 계산에도 사용.
function getTodaySummaryPublic() {
  const students = getStudentsSheet_().getDataRange().getValues();
  const today = formatDate_(new Date());
  const totals = {};
  const records = getRecordsSheet_().getDataRange().getValues();
  for (let i = 1; i < records.length; i++) {
    const status = records[i][5] || 'approved';
    if (status !== 'approved') continue;
    if (formatDate_(records[i][3]) !== today) continue;
    const sid = String(records[i][2]).trim();
    totals[sid] = (totals[sid] || 0) + (Number(records[i][4]) || 0);
  }
  const list = [];
  for (let i = 1; i < students.length; i++) {
    const sid = String(students[i][0]).trim();
    if (totals[sid]) list.push({ id: sid, name: students[i][4], total: totals[sid] });
  }
  list.sort((a, b) => b.total - a.total);
  return { goal: getDailyGoal_(), list: list };
}

// 이번 주(월요일부터 오늘까지) 승인된 기록만 학생별로 합산
function getWeekSummaryPublic() {
  const students = getStudentsSheet_().getDataRange().getValues();
  const now = new Date();
  const day = now.getDay(); // 0=일 ... 6=토
  const diffToMonday = (day === 0 ? -6 : 1) - day;
  const monday = new Date(now.getFullYear(), now.getMonth(), now.getDate() + diffToMonday);
  const mondayStr = formatDate_(monday);
  const totals = {};
  const records = getRecordsSheet_().getDataRange().getValues();
  for (let i = 1; i < records.length; i++) {
    const status = records[i][5] || 'approved';
    if (status !== 'approved') continue;
    const d = formatDate_(records[i][3]);
    if (d < mondayStr) continue;
    const sid = String(records[i][2]).trim();
    totals[sid] = (totals[sid] || 0) + (Number(records[i][4]) || 0);
  }
  const list = [];
  for (let i = 1; i < students.length; i++) {
    const sid = String(students[i][0]).trim();
    if (totals[sid]) list.push({ id: sid, name: students[i][4], total: totals[sid] });
  }
  list.sort((a, b) => b.total - a.total);
  return { weekStart: mondayStr, list: list };
}

/* ---- 연속 기록(스트릭) 계산 ----
 * 오늘(또는 오늘 기록이 아직 없다면 어제)부터 거꾸로 하루씩 확인하며
 * 승인된 기록이 끊기지 않고 이어진 날 수를 센다. */
function shiftDateStr_(dateStr, deltaDays) {
  const d = new Date(dateStr + 'T00:00:00');
  d.setDate(d.getDate() + deltaDays);
  return formatDate_(d);
}

function computeStreak_(dateMap, todayStr) {
  let anchor = todayStr;
  if (!dateMap[anchor]) {
    anchor = shiftDateStr_(todayStr, -1);
    if (!dateMap[anchor]) return 0;
  }
  let streak = 0;
  let cursor = anchor;
  while (dateMap[cursor]) {
    streak++;
    cursor = shiftDateStr_(cursor, -1);
  }
  return streak;
}

function getStreakSummaryPublic() {
  const students = getStudentsSheet_().getDataRange().getValues();
  const records = getRecordsSheet_().getDataRange().getValues();
  const byStudent = {};
  for (let i = 1; i < records.length; i++) {
    const status = records[i][5] || 'approved';
    if (status !== 'approved') continue;
    const sid = String(records[i][2]).trim();
    const d = formatDate_(records[i][3]);
    if (!byStudent[sid]) byStudent[sid] = {};
    byStudent[sid][d] = true;
  }
  const todayStr = formatDate_(new Date());
  const list = [];
  for (let i = 1; i < students.length; i++) {
    const sid = String(students[i][0]).trim();
    const dateMap = byStudent[sid];
    if (!dateMap) continue;
    const streak = computeStreak_(dateMap, todayStr);
    if (streak > 0) list.push({ id: sid, name: students[i][4], streak: streak });
  }
  list.sort((a, b) => b.streak - a.streak);
  return { list: list };
}

function getPendingRecordsPublic() {
  const students = getStudentsSheet_().getDataRange().getValues();
  const studentMap = {};
  for (let i = 1; i < students.length; i++) {
    studentMap[String(students[i][0]).trim()] = {
      grade: students[i][1], cls: students[i][2], number: students[i][3], name: students[i][4]
    };
  }
  const records = getRecordsSheet_().getDataRange().getValues();
  const list = [];
  for (let i = 1; i < records.length; i++) {
    const status = records[i][5] || 'approved';
    if (status !== 'pending') continue;
    const sid = String(records[i][2]).trim();
    if (!studentMap[sid]) continue;   // 삭제된 학생의 기록
    const s = studentMap[sid];
    list.push({
      grade: s.grade || '', cls: s.cls || '', number: s.number || '', name: s.name || '(알 수 없음)',
      date: formatDate_(records[i][3]), count: Number(records[i][4]) || 0, time: formatTime_(records[i][6]),
      type: typeLabel_(records[i][7]),
      source: String(records[i][8] || '')
    });
  }
  list.sort((a, b) => new Date(b.date) - new Date(a.date));
  return list;
}

// 승인 절차를 끈 경우 메인 화면 "오늘 입력된 기록" 목록
function getRecentRecordsPublic() {
  const students = getStudentsSheet_().getDataRange().getValues();
  const map = {};
  for (let i = 1; i < students.length; i++) map[String(students[i][0]).trim()] = { grade: students[i][1], cls: students[i][2], number: students[i][3], name: students[i][4] };
  const today = formatDate_(new Date());
  const records = getRecordsSheet_().getDataRange().getValues();
  const list = [];
  for (let i = records.length - 1; i >= 1 && list.length < 30; i--) {
    if (formatDate_(records[i][3]) !== today) continue;
    if ((records[i][5] || 'approved') === 'rejected') continue;
    const s = map[String(records[i][2]).trim()] || {};
    list.push({ grade: s.grade || '', cls: s.cls || '', number: s.number || '', name: s.name || '(알 수 없음)', date: formatDate_(records[i][3]), count: Number(records[i][4]) || 0, time: formatTime_(records[i][6]), type: typeLabel_(records[i][7]), source: String(records[i][8] || ''), status: records[i][5] || 'approved' });
  }
  return list;
}

/************ 기록 승인 (관리자 전용) ************/
function getPendingRecords(token) {
  if (!checkAdminToken_(token)) throw new Error('권한이 없습니다.');
  const students = getStudentsSheet_().getDataRange().getValues();
  const studentMap = {};
  for (let i = 1; i < students.length; i++) {
    studentMap[String(students[i][0]).trim()] = {
      grade: students[i][1], cls: students[i][2], number: students[i][3], name: students[i][4]
    };
  }
  const records = getRecordsSheet_().getDataRange().getValues();
  const list = [];
  for (let i = 1; i < records.length; i++) {
    const status = records[i][5] || 'approved';
    if (status !== 'pending') continue;
    const sid = String(records[i][2]).trim();
    if (!studentMap[sid]) continue;   // 삭제된 학생의 기록
    const s = studentMap[sid];
    list.push({
      recordId: records[i][0],
      grade: s.grade || '', cls: s.cls || '', number: s.number || '', name: s.name || '(알 수 없음)',
      date: formatDate_(records[i][3]),
      count: Number(records[i][4]) || 0,
      time: formatTime_(records[i][6]),
      type: typeLabel_(records[i][7]),
      source: String(records[i][8] || '')
    });
  }
  list.sort((a, b) => new Date(a.date) - new Date(b.date));
  return list;
}

function setRecordStatus_(token, recordId, status) {
  if (!checkAdminToken_(token)) throw new Error('권한이 없습니다.');
  const sh = getRecordsSheet_();
  const data = sh.getDataRange().getValues();
  for (let i = 1; i < data.length; i++) {
    if (String(data[i][0]).trim() === String(recordId).trim()) {
      sh.getRange(i + 1, 6).setValue(status);
      return { ok: true };
    }
  }
  return { ok: false, message: '기록을 찾을 수 없습니다.' };
}

function approveRecord(token, recordId) { return setRecordStatus_(token, recordId, 'approved'); }
function rejectRecord(token, recordId) { return setRecordStatus_(token, recordId, 'rejected'); }

/************ 학생별 기록 관리 (관리자 전용 - 학생 관리 페이지에서 사용) ************/
function getStudentRecordsForAdmin(token, studentId) {
  if (!checkAdminToken_(token)) throw new Error('권한이 없습니다.');
  const students = getStudentsSheet_().getDataRange().getValues();
  const target = String(studentId).trim();
  let info = null;
  for (let i = 1; i < students.length; i++) {
    if (String(students[i][0]).trim() === target) {
      info = { grade: students[i][1], cls: students[i][2], number: students[i][3], name: students[i][4] };
      break;
    }
  }
  if (!info) return { notFound: true };
  const records = getRecordsSheet_().getDataRange().getValues();
  const list = [];
  for (let i = 1; i < records.length; i++) {
    if (String(records[i][2]).trim() === target) {
      list.push({
        recordId: records[i][0],
        date: formatDate_(records[i][3]),
        count: Number(records[i][4]) || 0,
        status: records[i][5] || 'approved',
        time: formatTime_(records[i][6]),
        type: typeLabel_(records[i][7]),
        source: String(records[i][8] || '')
      });
    }
  }
  list.sort((a, b) => new Date(b.date) - new Date(a.date));
  return { info: info, records: list, types: getJumpTypes_() };
}

function updateRecordAdmin(token, recordId, count, status, typeStr) {
  if (!checkAdminToken_(token)) throw new Error('권한이 없습니다.');
  const cnt = Number(count);
  if (isNaN(cnt) || cnt < 0) return { ok: false, message: '올바른 횟수를 입력하세요.' };
  const sh = getRecordsSheet_();
  const data = sh.getDataRange().getValues();
  for (let i = 1; i < data.length; i++) {
    if (String(data[i][0]).trim() === String(recordId).trim()) {
      sh.getRange(i + 1, 5).setValue(cnt);
      sh.getRange(i + 1, 6).setValue(status);
      if (typeStr !== undefined && typeStr !== null) {
        const t = String(typeStr).trim();
        sh.getRange(i + 1, 8).setValue(t === NO_TYPE_LABEL ? '' : t);
      }
      return { ok: true };
    }
  }
  return { ok: false, message: '기록을 찾을 수 없습니다.' };
}

function deleteRecordAdmin(token, recordId) {
  if (!checkAdminToken_(token)) throw new Error('권한이 없습니다.');
  const sh = getRecordsSheet_();
  const data = sh.getDataRange().getValues();
  for (let i = 1; i < data.length; i++) {
    if (String(data[i][0]).trim() === String(recordId).trim()) {
      sh.deleteRow(i + 1);
      return { ok: true };
    }
  }
  return { ok: false, message: '기록을 찾을 수 없습니다.' };
}

/************ 진단용 (문제 확인 시 편집기에서 직접 실행) ************/
function debugFindStudent(id) {
  const students = getStudentsSheet_().getDataRange().getValues();
  const target = String(id).trim();
  Logger.log('찾는 ID: [' + target + ']');
  for (let i = 1; i < students.length; i++) {
    Logger.log('행 ' + (i + 1) + ' ID: [' + String(students[i][0]).trim() + '] 일치여부: ' + (String(students[i][0]).trim() === target));
  }
}


/************ 테마(색상) 설정 — 관리자 메뉴에서 변경, 모든 화면에 적용 ************/
const THEME_PRESETS_ = [
  { id: 'coral',  name: '코랄',   accent: '#F26A3D' },
  { id: 'mint',   name: '민트',   accent: '#12968A' },
  { id: 'sky',    name: '하늘',   accent: '#0EA5E9' },
  { id: 'violet', name: '보라',   accent: '#6C5CE7' },
  { id: 'green',  name: '초록',   accent: '#16A34A' },
  { id: 'amber',  name: '주황',   accent: '#E08A0B' },
  { id: 'rose',   name: '로즈',   accent: '#E11D48' },
  { id: 'slate',  name: '슬레이트', accent: '#4B5B6E' }
];
const THEME_BGS_ = [
  { id: 'light', name: '연회색 (기본)', color: '#F3F5F8' },
  { id: 'warm',  name: '따뜻한 베이지', color: '#F7F4EE' },
  { id: 'white', name: '흰색',          color: '#FFFFFF' },
  { id: 'tint',  name: '강조색 연하게', color: 'accent' }
];

function hexToRgb_(hex) {
  const h = String(hex || '').replace('#', '');
  if (!/^[0-9a-fA-F]{6}$/.test(h)) return null;
  return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)];
}
function rgbToHex_(rgb) {
  return '#' + rgb.map(function (v) { v = Math.max(0, Math.min(255, Math.round(v))); return (v < 16 ? '0' : '') + v.toString(16); }).join('').toUpperCase();
}
// 두 색을 t(0~1) 비율로 섞는다 (t=1이면 b)
function mixHex_(a, b, t) {
  const x = hexToRgb_(a), y = hexToRgb_(b);
  return rgbToHex_([0, 1, 2].map(function (i) { return x[i] + (y[i] - x[i]) * t; }));
}

function getTheme_() {
  const p = PropertiesService.getScriptProperties();
  let accent = String(p.getProperty('THEME_ACCENT') || '').trim();
  if (!hexToRgb_(accent)) accent = THEME_PRESETS_[0].accent;
  let bg = String(p.getProperty('THEME_BG') || 'light');
  if (!THEME_BGS_.some(function (b) { return b.id === bg; })) bg = 'light';
  return { accent: accent.toUpperCase(), bg: bg };
}

function getTheme() {
  const t = getTheme_();
  return { accent: t.accent, bg: t.bg, presets: THEME_PRESETS_, bgs: THEME_BGS_ };
}

function setTheme(token, obj) {
  if (!checkAdminToken_(token)) throw new Error('권한이 없습니다.');
  obj = obj || {};
  let accent = String(obj.accent || '').trim();
  if (!hexToRgb_(accent)) return { ok: false, message: '색상 값이 올바르지 않습니다. (#RRGGBB)' };
  let bg = String(obj.bg || 'light');
  if (!THEME_BGS_.some(function (b) { return b.id === bg; })) bg = 'light';
  const p = PropertiesService.getScriptProperties();
  p.setProperty('THEME_ACCENT', accent.toUpperCase());
  p.setProperty('THEME_BG', bg);
  return { ok: true, theme: getTheme_() };
}

/************ 줄넘기 판정기(카메라 모션 인식) 연동 ************/
// 판정기 페이지(GitHub Pages, 별도 파일)는 이 웹앱 주소를 ?app= 으로 받아
//   GET {app}?api=rope_x_who&t=토큰            → 학생 정보·오늘 합계·목표
//   GET {app}?api=rope_x_save&t=토큰&count=N&…  → 기록 저장
// 두 가지를 호출합니다. 토큰은 학생이 메인 화면에서 "카메라로 뛰기"를 누를 때 발급되며 3시간 뒤 사라집니다.
const DEFAULT_CAMERA_URL = 'https://musicalpe.github.io/jump-rope-checker/';
const CAMERA_TOKEN_TTL_SEC = 3 * 60 * 60;

function getCameraSettings_() {
  const p = PropertiesService.getScriptProperties();
  const sens = Number(p.getProperty('CAMERA_SENS'));
  return {
    enabled: p.getProperty('CAMERA_ENABLED') === '1',
    autoApprove: p.getProperty('CAMERA_AUTO_APPROVE') !== '0',   // 카메라가 센 기록은 기본으로 바로 승인 (껍데기 2판부터)
    sens: (sens >= 6 && sens <= 16) ? Math.round(sens) : 10,
    url: (p.getProperty('CAMERA_URL') || DEFAULT_CAMERA_URL).trim() || DEFAULT_CAMERA_URL
  };
}

// 메인 화면용 (누구나): "카메라로 뛰기" 버튼을 보일지만 알려준다
function getCameraSettings() {
  const c = getCameraSettings_();
  return { enabled: c.enabled };
}

function getCameraSettingsAdmin(token) {
  if (!checkAdminToken_(token)) throw new Error('권한이 없습니다.');
  return getCameraSettings_();
}

function setCameraSettings(token, obj) {
  if (!checkAdminToken_(token)) throw new Error('권한이 없습니다.');
  obj = obj || {};
  const p = PropertiesService.getScriptProperties();
  let sens = Math.round(Number(obj.sens));
  if (!(sens >= 6 && sens <= 16)) sens = 10;
  let url = String(obj.url || '').trim();
  if (!url) url = DEFAULT_CAMERA_URL;
  if (!/^https:\/\//.test(url)) return { ok: false, message: '판정기 주소는 https:// 로 시작해야 합니다.' };
  p.setProperty('CAMERA_ENABLED', obj.enabled ? '1' : '0');
  p.setProperty('CAMERA_AUTO_APPROVE', obj.autoApprove ? '1' : '0');
  p.setProperty('CAMERA_SENS', String(sens));
  p.setProperty('CAMERA_URL', url);
  return { ok: true, settings: getCameraSettings_() };
}

// 메인 화면 "카메라로 뛰기": 학생·종류를 확인하고 판정기로 갈 주소를 만들어 준다
function issueCameraToken(studentId, typeStr) {
  const c = getCameraSettings_();
  if (!c.enabled) return { ok: false, message: '선생님이 카메라 판정기 사용을 켜지 않았습니다.' };
  const info = getStudentInfo(String(studentId || '').trim());
  if (!info) return { ok: false, message: '학생 정보를 찾을 수 없습니다.' };
  const type = String(typeStr || '').trim();
  if (!type) return { ok: false, message: '줄넘기 종류를 선택하세요.' };
  const token = Utilities.getUuid().replace(/-/g, '').slice(0, 20);
  CacheService.getScriptCache().put('CAM_' + token, JSON.stringify({ sid: info.id, type: type }), CAMERA_TOKEN_TTL_SEC);
  const url = c.url + (c.url.indexOf('?') === -1 ? '?' : '&') +
    'app=' + encodeURIComponent(ScriptApp.getService().getUrl()) +
    '&t=' + token + '&kind=' + encodeURIComponent(type) + '&sens=' + c.sens + '&target=rope&club=1';   // 판정기도 '클럽' 글자로
  return { ok: true, url: url };
}

function cameraJson_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}

// 오늘 그 학생의 합계 (거절된 기록 제외, 승인 대기 포함 — 판정기 화면의 "오늘 N회" 표시용)
function todayTotalForStudent_(sid) {
  const today = formatDate_(new Date());
  const records = getRecordsSheet_().getDataRange().getValues();
  let sum = 0;
  for (let i = 1; i < records.length; i++) {
    if (String(records[i][2]).trim() !== sid) continue;
    if (formatDate_(records[i][3]) !== today) continue;
    if ((records[i][5] || 'approved') === 'rejected') continue;
    sum += Number(records[i][4]) || 0;
  }
  return sum;
}

function handleCameraApi_(q) {
  try {
    const api = String(q.api || '');
    const c = getCameraSettings_();
    if (!c.enabled) return cameraJson_({ ok: false, error: '카메라 판정기 사용이 꺼져 있습니다.' });
    const raw = q.t ? CacheService.getScriptCache().get('CAM_' + String(q.t)) : null;
    if (!raw) return cameraJson_({ ok: false, error: '연결이 만료됐어요. 앱에서 "카메라로 뛰기"를 다시 눌러 주세요.' });
    const link = JSON.parse(raw);
    const info = getStudentInfo(link.sid);
    if (!info) return cameraJson_({ ok: false, error: '학생 정보를 찾을 수 없습니다.' });
    const goal = getDailyGoal_();

    if (api === 'rope_x_who') {
      return cameraJson_({ ok: true, data: {
        학년: info.grade, 반: info.cls, 번호: info.number, 이름: info.name,
        오늘: todayTotalForStudent_(info.id), 하루목표: goal, 최소: 1, 방: 1   // 방: 친구들과 함께 뛰기(학생 방)를 쓸 수 있음 (6판)
      } });
    }
    if (api === 'rope_x_save') {
      const cnt = Math.round(Number(q.count));
      if (!cnt || cnt < 1) return cameraJson_({ ok: false, error: '1회 이상일 때만 기록할 수 있어요.' });
      const bst = Math.max(0, Math.min(Math.round(Number(q.best) || 0), cnt));   // 5판: 판정기가 센 한 번에 최고 연속
      if (cnt > 5000) return cameraJson_({ ok: false, error: '횟수가 너무 큽니다.' });
      const type = link.type;
      const now = new Date();
      const dateStr = formatDate_(now);
      const timeStr = Utilities.formatDate(now, Session.getScriptTimeZone(), 'HH:mm');
      // 학생 방(친구들과 함께 뛰기) 기록은 늘 승인 대기 · 같은 회차는 한 번만 · 따로 한 줄로 (선생님이 한꺼번에 승인)
      const inRoom = q.room === '1', runKey = inRoom ? 'JL_sv_' + String(q.t) + '_' + String(q.run || '').replace(/[^A-Za-z0-9]/g, '').slice(0, 24) : '';
      if (inRoom && CacheService.getScriptCache().get(runKey)) return cameraJson_({ ok: true, data: { 횟수: cnt, 오늘: todayTotalForStudent_(info.id), 하루목표: goal, 달성: false, 승인대기: true, 이미: true } });
      const status = inRoom ? 'pending' : (c.autoApprove || !approvalOn_()) ? 'approved' : 'pending';
      const sh = getRecordsSheet_();
      const data = sh.getDataRange().getValues();
      const pb = studentPB_(studentMarks_(data, info.id, dateStr), cnt, bst);   // 7판
      let rowIndex = -1;
      for (let i = 1; i < data.length; i++) {
        if (String(data[i][2]).trim() === info.id && formatDate_(data[i][3]) === dateStr &&
            String(data[i][7] || '').trim() === type) { rowIndex = i + 1; break; }
      }
      if (inRoom) rowIndex = -1;
      if (rowIndex > 0) {
        // 같은 날·같은 종류 기록이 있으면 거기에 더한다 ("한 번 더 뛰기"로 여러 번 뛰어도 합산). 거절된 기록이면 새 값으로.
        const prevStatus = String(data[rowIndex - 1][5] || 'approved');
        const prev = prevStatus === 'rejected' ? 0 : (Number(data[rowIndex - 1][4]) || 0);
        sh.getRange(rowIndex, 5).setValue(prev + cnt);
        sh.getRange(rowIndex, 6).setValue(status);
        sh.getRange(rowIndex, 7).setValue(timeStr);
        sh.getRange(rowIndex, 8).setValue(type);
        sh.getRange(rowIndex, 9).setValue('camera');
        const prevBest = prevStatus === 'rejected' ? 0 : (Number(data[rowIndex - 1][9]) || 0);
        if (bst > prevBest || prevStatus === 'rejected') sh.getRange(rowIndex, 10).setValue(bst > 0 ? bst : '');
      } else {
        sh.appendRow([Utilities.getUuid(), now, info.id, dateStr, cnt, status, timeStr, type, 'camera', bst > 0 ? bst : '']);
      }
      if (inRoom) CacheService.getScriptCache().put(runKey, '1', LITE_TTL_);
      const todayTotal = todayTotalForStudent_(info.id);
      return cameraJson_({ ok: true, data: { 횟수: cnt, 오늘: todayTotal, 하루목표: goal, 달성: todayTotal >= goal, 승인대기: status === 'pending',
        하루최고: pb.day ? { 오늘: pb.day.today, 전: pb.day.prev } : null, 연속최고: pb.best ? { 연속: pb.best.best, 전: pb.best.prev } : null } });
    }
    return cameraJson_({ ok: false, error: '알 수 없는 요청: ' + api });
  } catch (err) {
    return cameraJson_({ ok: false, error: String((err && err.message) || err) });
  }
}

/************ 오늘의 한마디 (AI 응원 문구) ************
 * - 관리자 메뉴에서 Gemini API 키를 저장하면, 하루에 한 번 AI가 새 문구를 만들어 저장해둡니다.
 * - 키가 없거나 호출이 실패하면 기본 문구 중 하나를 보여줍니다. (화면이 멈추지 않도록 절대 오류를 던지지 않음)
 * - 한 번 만든 문구는 그날 하루 동안 재사용하므로 API 호출은 하루 1~2번 수준입니다.
 */
const GEMINI_MODELS_ = ['gemini-2.5-flash', 'gemini-2.0-flash', 'gemini-1.5-flash']; // 앞에서부터 시도, 안 되면 다음 모델
const MOTIVATION_FALLBACK_ = [
  '오늘의 작은 도약이 내일의 큰 성장을 만듭니다!',
  '꾸준함이 실력입니다. 오늘도 줄넘기 한 번 더!',
  '땀 흘린 만큼 튼튼해지는 우리 친구들, 최고예요!',
  '어제보다 한 번 더! 나와의 약속을 지켜봐요.',
  '건강한 습관은 매일의 반복에서 시작됩니다.'
];

function fallbackMotivation_() {
  const day = Number(Utilities.formatDate(new Date(), Session.getScriptTimeZone(), 'D')) || 0;
  return MOTIVATION_FALLBACK_[day % MOTIVATION_FALLBACK_.length]; // 같은 날엔 같은 문구
}

// 메인 화면이 호출. 반환: { text, source: 'ai' | 'default', date }
function generateMotivationMessage() {
  try {
    const props = PropertiesService.getScriptProperties();
    const today = formatDate_(new Date());
    if (props.getProperty('MOTIVATION_DATE') === today && props.getProperty('MOTIVATION_TEXT')) {
      return { text: props.getProperty('MOTIVATION_TEXT'), source: props.getProperty('MOTIVATION_SOURCE') || 'ai', date: today };
    }
    const apiKey = props.getProperty('GEMINI_KEY');
    if (apiKey) {
      const result = callGeminiForMotivation_(apiKey);
      if (result.ok) {
        props.setProperties({ MOTIVATION_DATE: today, MOTIVATION_TEXT: result.text, MOTIVATION_SOURCE: 'ai', MOTIVATION_MODEL: result.model }); props.deleteProperty('MOTIVATION_ERROR');   // 빈 값으로 두면 스크립트 속성 화면에서 저장이 막힘
        return { text: result.text, source: 'ai', date: today };
      }
      // 실패: 하루 동안 계속 재시도하지 않도록 기본 문구를 오늘 값으로 저장하고, 오류는 관리자 화면에 표시
      props.setProperties({ MOTIVATION_DATE: today, MOTIVATION_TEXT: fallbackMotivation_(), MOTIVATION_SOURCE: 'default', MOTIVATION_ERROR: result.error || '알 수 없는 오류' });
    }
    return { text: fallbackMotivation_(), source: 'default', date: today };
  } catch (err) {
    return { text: fallbackMotivation_(), source: 'default', date: '' };
  }
}

function buildMotivationPrompt_() {
  const summary = getStudentsSummary();
  const list = summary.list || [];
  const totalJumps = list.reduce(function (s, r) { return s + r.total; }, 0);
  const today = getTodaySummaryPublic();
  const todayJumps = (today.list || []).reduce(function (s, r) { return s + (Number(r.total) || 0); }, 0);   // 13판: 학생 이름은 제미나이에 보내지 않음 (반 전체 수치만)
  const streak = getStreakSummaryPublic();
  const types = getJumpTypes_();
  return '너는 초등학생들의 줄넘기 운동을 지도하는 체육 선생님이다.\n' +
    '우리 반 상황: 참여 학생 ' + list.length + '명, 누적 줄넘기 ' + totalJumps + '회.\n' +
    (today.list.length ? ('오늘 뛴 학생 ' + today.list.length + '명, 오늘 모두 ' + todayJumps + '회.\n') : '오늘은 아직 승인된 기록이 없다.\n') +
    (streak.list.length ? ('가장 오래 이어 뛴 기록: ' + streak.list[0].streak + '일 연속.\n') : '') +
    '연습하는 줄넘기 종류: ' + types.join(', ') + '.\n' +
    '오늘 날짜: ' + formatDate_(new Date()) + '.\n' +
    '이 상황에 맞게 학생들을 격려하고 꾸준한 운동 습관을 응원하는 한국어 문장을 1~2문장, 60자 이내로 써줘. ' +
    '학생 한 사람을 가리키지 말고 우리 반 전체를 함께 응원해줘. 매일 다른 느낌이 나도록 표현을 바꿔줘. ' +
    '따옴표, 이모지, 설명 없이 문장만 출력해.';
}

// 이 키로 쓸 수 있는 모델을 구글에 직접 물어본다 (generateContent 지원 모델만, 텍스트용 우선).
// 반환: { ok, models: ['gemini-2.5-flash', ...], error }
function listGeminiModels_(apiKey) {
  try {
    const res = UrlFetchApp.fetch('https://generativelanguage.googleapis.com/v1beta/models?pageSize=100&key=' + encodeURIComponent(apiKey),
      { method: 'get', muteHttpExceptions: true });
    const code = res.getResponseCode();
    const body = res.getContentText();
    if (code !== 200) {
      let msg = ''; try { msg = JSON.parse(body).error.message || ''; } catch (e) { msg = body.slice(0, 200); }
      return { ok: false, models: [], error: 'ListModels HTTP ' + code + ' ' + msg };
    }
    const json = JSON.parse(body);
    const names = (json.models || [])
      .filter(function (m) { return (m.supportedGenerationMethods || []).indexOf('generateContent') !== -1; })
      .map(function (m) { return String(m.name || '').replace(/^models\//, ''); })
      .filter(function (n) { return /gemini/i.test(n) && !/(image|tts|audio|live|embedding|vision|thinking-exp)/i.test(n); });
    // flash 계열을 앞으로, 그 안에서는 버전 높은 순(문자열 역순으로 대략)
    names.sort(function (a, b) {
      const fa = /flash/.test(a) ? 0 : 1, fb = /flash/.test(b) ? 0 : 1;
      if (fa !== fb) return fa - fb;
      return b.localeCompare(a);
    });
    return { ok: true, models: names, error: '' };
  } catch (err) {
    return { ok: false, models: [], error: 'ListModels ' + String(err) };
  }
}

function callGeminiForMotivation_(apiKey) {
  const prompt = buildMotivationPrompt_();
  const errors = [];

  function tryModel(model) {
    try {
      const res = UrlFetchApp.fetch(
        'https://generativelanguage.googleapis.com/v1beta/models/' + model + ':generateContent?key=' + encodeURIComponent(apiKey),
        { method: 'post', contentType: 'application/json',
          payload: JSON.stringify({ contents: [{ parts: [{ text: prompt }] }], generationConfig: { temperature: 1.0, maxOutputTokens: 300 } }),
          muteHttpExceptions: true }
      );
      const code = res.getResponseCode();
      const body = res.getContentText();
      if (code === 200) {
        const json = JSON.parse(body);
        const cand = json.candidates && json.candidates[0];
        const text = cand && cand.content && cand.content.parts && cand.content.parts.map(function (p) { return p.text || ''; }).join('');
        if (text && text.trim()) return { ok: true, text: String(text).trim().replace(/^["'“”]+|["'“”]+$/g, ''), model: model };
        errors.push(model + ': 응답에 문구가 없음' + (cand && cand.finishReason ? ' (' + cand.finishReason + ')' : ''));
        return { ok: false, stop: false };
      }
      let msg = ''; try { msg = JSON.parse(body).error.message || ''; } catch (e) { msg = body.slice(0, 200); }
      errors.push(model + ': HTTP ' + code + ' ' + msg);
      return { ok: false, stop: (code === 400 || code === 401 || code === 403) }; // 키 자체 문제면 더 시도해도 소용없음
    } catch (err) {
      errors.push(model + ': ' + String(err));
      return { ok: false, stop: false };
    }
  }

  // 1) 먼저 알려진 모델 이름으로 시도
  for (let i = 0; i < GEMINI_MODELS_.length; i++) {
    const r = tryModel(GEMINI_MODELS_[i]);
    if (r.ok) return r;
    if (r.stop) return { ok: false, error: errors.join('  |  ') };
  }
  // 2) 전부 실패(대개 모델 이름이 바뀐 경우) → 이 키로 쓸 수 있는 모델 목록을 받아와서 다시 시도
  const listed = listGeminiModels_(apiKey);
  if (!listed.ok) errors.push(listed.error);
  const candidates = listed.models.filter(function (m) { return GEMINI_MODELS_.indexOf(m) === -1; }).slice(0, 4);
  for (let i = 0; i < candidates.length; i++) {
    const r = tryModel(candidates[i]);
    if (r.ok) return r;
    if (r.stop) break;
  }
  if (listed.ok && listed.models.length === 0) errors.push('이 키로 사용할 수 있는 텍스트 생성 모델이 없습니다. (Gemini API가 켜진 키인지 확인)');
  return { ok: false, error: errors.join('  |  ') };
}

// 관리자 메뉴 "사용 가능한 모델 확인" 버튼
function getGeminiModelList(token) {
  if (!checkAdminToken_(token)) throw new Error('권한이 없습니다.');
  const apiKey = PropertiesService.getScriptProperties().getProperty('GEMINI_KEY');
  if (!apiKey) return { ok: false, message: 'API 키가 저장되어 있지 않습니다.' };
  const r = listGeminiModels_(apiKey);
  return r.ok ? { ok: true, models: r.models } : { ok: false, message: r.error };
}

/* ---- 관리자 메뉴용 ---- */
function getMotivationSettings(token) {
  if (!checkAdminToken_(token)) throw new Error('권한이 없습니다.');
  const p = PropertiesService.getScriptProperties();
  const key = p.getProperty('GEMINI_KEY') || '';
  return {
    hasKey: !!key,
    keyMasked: key ? (key.slice(0, 6) + '…' + key.slice(-4)) : '',
    lastDate: p.getProperty('MOTIVATION_DATE') || '',
    lastText: p.getProperty('MOTIVATION_TEXT') || '',
    lastSource: p.getProperty('MOTIVATION_SOURCE') || '',
    lastModel: p.getProperty('MOTIVATION_MODEL') || '',
    lastError: p.getProperty('MOTIVATION_ERROR') || ''
  };
}

// 키 저장(빈 문자열이면 키 삭제 → 기본 문구로 돌아감). 저장 직후 바로 한 번 생성해 보고 결과를 돌려준다.
function saveGeminiApiKey(token, key) {
  if (!checkAdminToken_(token)) throw new Error('권한이 없습니다.');
  const p = PropertiesService.getScriptProperties();
  const k = String(key || '').trim();
  if (!k) {
    p.deleteProperty('GEMINI_KEY');
    p.deleteProperty('MOTIVATION_DATE'); p.deleteProperty('MOTIVATION_TEXT'); p.deleteProperty('MOTIVATION_SOURCE'); p.deleteProperty('MOTIVATION_ERROR');
    return { ok: true, removed: true };
  }
  if (k.length < 20) return { ok: false, message: 'API 키가 너무 짧습니다. 복사가 제대로 됐는지 확인하세요.' };
  p.setProperty('GEMINI_KEY', k);
  return regenerateMotivationNow(token);
}

// "지금 새 문구 만들기" 버튼: 오늘 문구를 새로 만들어 저장
function regenerateMotivationNow(token) {
  if (!checkAdminToken_(token)) throw new Error('권한이 없습니다.');
  const p = PropertiesService.getScriptProperties();
  const apiKey = p.getProperty('GEMINI_KEY');
  if (!apiKey) return { ok: false, message: 'API 키가 저장되어 있지 않습니다.' };
  const today = formatDate_(new Date());
  const result = callGeminiForMotivation_(apiKey);
  if (result.ok) {
    p.setProperties({ MOTIVATION_DATE: today, MOTIVATION_TEXT: result.text, MOTIVATION_SOURCE: 'ai', MOTIVATION_MODEL: result.model }); p.deleteProperty('MOTIVATION_ERROR');
    return { ok: true, text: result.text, model: result.model };
  }
  p.setProperty('MOTIVATION_ERROR', result.error || '알 수 없는 오류');
  return { ok: false, message: result.error || '알 수 없는 오류' };
}

/************ 급수 인증 (3판) ************
 * Levels 시트: StudentID, Level(급수 번호 0~), Item(항목 번호 0~), PassedAt(yyyy-MM-dd), By
 * 급수표(이름·항목·횟수)는 화면이 EXTRA_SETTINGS.levels 에 두고, 여기는 "누가 몇 급 몇 번 항목을 언제 통과했는지"만 저장
 * 지금 급수는 화면이 계산 (앞 급수부터 모든 항목을 통과한 만큼) */
const LEVELS_HEADER_ = ['StudentID', 'Level', 'Item', 'PassedAt', 'By'];
function getLevelsSheet_() {
  const ss = getSS_();
  let sh = ss.getSheetByName(SHEET_LEVELS);
  if (!sh) { sh = ss.insertSheet(SHEET_LEVELS); sh.appendRow(LEVELS_HEADER_); }
  return sh;
}
// 누구나: { 학생ID: [[급수, 항목, 날짜], ...] } (학생 화면·메인 화면의 급수 띠에 씀)
function getLevelsPublic() {
  const v = getLevelsSheet_().getDataRange().getValues();
  const out = {};
  for (let i = 1; i < v.length; i++) {
    const id = String(v[i][0]).trim();
    if (!id) continue;
    const d = v[i][3] instanceof Date ? formatDate_(v[i][3]) : String(v[i][3] || '').slice(0, 10);
    (out[id] = out[id] || []).push([Number(v[i][1]), Number(v[i][2]), d]);
  }
  return out;
}
// 관리자: changes = [{ id, level, item, pass: true/false, date? }] → 통과는 한 줄 추가(이미 있으면 그대로), 취소는 그 줄 삭제
function saveLevelPasses(token, changes) {
  if (!checkAdminToken_(token)) throw new Error('권한이 없습니다.');
  const lock = LockService.getScriptLock();
  lock.waitLock(20000);
  try {
    const sh = getLevelsSheet_();
    const v = sh.getDataRange().getValues();
    const rowOf = {};
    for (let i = 1; i < v.length; i++) rowOf[String(v[i][0]).trim() + '|' + Number(v[i][1]) + '|' + Number(v[i][2])] = i + 1;
    const today = formatDate_(new Date());
    const add = [], del = [];
    (Array.isArray(changes) ? changes : []).slice(0, 2000).forEach(function (c) {
      const id = String(c && c.id || '').trim();
      const lv = Math.round(Number(c.level)), it = Math.round(Number(c.item));
      if (!id || !(lv >= 0 && lv < 30) || !(it >= 0 && it < 30)) return;
      const k = id + '|' + lv + '|' + it;
      if (c.pass) {
        if (rowOf[k]) return;
        const d = /^\d{4}-\d{2}-\d{2}$/.test(String(c.date || '')) ? String(c.date) : today;
        add.push([id, lv, it, d, 'teacher']); rowOf[k] = -1;
      } else if (rowOf[k] > 0) del.push(rowOf[k]);
    });
    del.sort(function (a, b) { return b - a; }).forEach(function (r) { sh.deleteRow(r); });
    if (add.length) sh.getRange(sh.getLastRow() + 1, 1, add.length, LEVELS_HEADER_.length).setValues(add);
  } finally {
    lock.releaseLock();
  }
  return getLevelsPublic();
}

/************ 점프 Live (Lite) — 클럽 시트 스크립트만으로 돌리는 수업 방 (6판) ************
 * Firebase 같은 바깥 서버 없이, 이 스크립트의 캐시(최대 6시간)에 잠깐 두었다가 방을 닫으면 지움. 시트에는 쓰지 않음
 * (끝난 회차 결과는 선생님 화면이 addLiveRecordsAdmin 으로 한꺼번에 기록)
 * 선생님 화면: liteOpenRoom(관리자 토큰) → 방 열쇠(owner)를 받아 liteSetControl · litePull · liteCloseRoom 에 씀
 * 학생 기기: liteInfo(방 정보·신호·들어온 번호) · liteSend(내 상태를 보내고 지금 신호를 받음) — 3초쯤마다 */
const LITE_TTL_ = 6 * 60 * 60;
const LITE_ST_ = ['ready', 'away', 'hand', 'jump', 'stop', 'hidden', 'off'];
function liteKey_(room, k) { return 'JL_' + room + '_' + k; }
function liteRoom_(room) {
  const r = String(room || '');
  if (!/^[A-Za-z0-9_-]{16,64}$/.test(r)) throw new Error('방 번호가 올바르지 않습니다.');
  return r;
}
function liteOwner_(room, owner) {
  const c = CacheService.getScriptCache().get(liteKey_(room, 'own'));
  if (!c || c !== String(owner || '')) throw new Error('방이 닫혔거나 방 열쇠가 맞지 않습니다.');
}
function liteJson_(s, d) { try { return s ? JSON.parse(s) : d; } catch (e) { return d; } }
function liteOpenRoom(token, room, meta) {
  if (!checkAdminToken_(token)) throw new Error('권한이 없습니다. 관리자 비밀번호로 다시 로그인해 주세요.');
  room = liteRoom_(room);
  const m = { at: Date.now() };
  ['g', 'c', 'max'].forEach(function (k) { m[k] = Math.max(0, Math.min(60, Math.round(Number(meta && meta[k]) || 0))); });
  if (meta && typeof meta.list === 'string' && /^[0-9,:\-]{0,200}$/.test(meta.list)) m.list = meta.list;
  if (meta && typeof meta.tc === 'string' && /^[0-9,\-]{0,200}$/.test(meta.tc)) m.tc = meta.tc;   // 10판: 선생님 자리(0번)가 있는 반 "5-1,0-0"
  const owner = Utilities.getUuid().replace(/-/g, '');
  const put = {};
  put[liteKey_(room, 'own')] = owner;
  put[liteKey_(room, 'meta')] = JSON.stringify(m);
  put[liteKey_(room, 'ctl')] = JSON.stringify({ ph: 'open' });
  put[liteKey_(room, 'devs')] = '[]';
  CacheService.getScriptCache().putAll(put, LITE_TTL_);
  return { owner: owner, t: Date.now() };
}
function liteSetControl(room, owner, ctl) {
  room = liteRoom_(room); liteOwner_(room, owner);
  if (!ctl || typeof ctl !== 'object' || !/^(open|go|end)$/.test(String(ctl.ph))) throw new Error('신호 형식이 올바르지 않습니다.');
  const s = JSON.stringify(ctl);
  if (s.length > 2000) throw new Error('신호가 너무 깁니다.');
  CacheService.getScriptCache().put(liteKey_(room, 'ctl'), s, LITE_TTL_);
  return { t: Date.now() };
}
function liteDevList_(room) { return liteJson_(CacheService.getScriptCache().get(liteKey_(room, 'devs')), []); }
function liteDevs_(room) {
  const ids = liteDevList_(room), out = {};
  if (!ids.length) return out;
  const got = CacheService.getScriptCache().getAll(ids.map(function (d) { return liteKey_(room, 'd_' + d); }));
  ids.forEach(function (d) { const v = got[liteKey_(room, 'd_' + d)]; if (v) out[d] = liteJson_(v, null); });
  return out;
}
function litePull(room, owner) {
  room = liteRoom_(room); liteOwner_(room, owner);
  return { t: Date.now(), devs: liteDevs_(room) };
}
function liteCloseRoom(room, owner) {
  room = liteRoom_(room); liteOwner_(room, owner);
  const meta = liteJson_(CacheService.getScriptCache().get(liteKey_(room, 'meta')), {});
  const keys = ['own', 'meta', 'ctl', 'devs', 'ppl'].map(function (k) { return liteKey_(room, k); })
    .concat(liteDevList_(room).map(function (d) { return liteKey_(room, 'd_' + d); }))
    .concat(meta && meta.code ? ['JL_code_' + meta.code] : []);
  CacheService.getScriptCache().removeAll(keys);
  return { t: Date.now() };
}
function liteInfo(room) {
  room = liteRoom_(room);
  const c = CacheService.getScriptCache(), got = c.getAll([liteKey_(room, 'meta'), liteKey_(room, 'ctl')]);
  const meta = liteJson_(got[liteKey_(room, 'meta')], null);
  if (!meta) return { t: Date.now(), closed: true };
  const devs = liteDevs_(room), taken = [];
  Object.keys(devs).forEach(function (k) { const d = devs[k]; if (d && d.st !== 'off' && Date.now() - (d.t || 0) < 30000) taken.push({ g: d.g, c: d.c, n: d.n }); });
  return { t: Date.now(), meta: meta, ctl: liteJson_(got[liteKey_(room, 'ctl')], null), taken: taken };
}
function liteSend(room, dev, data, wantMeta) {
  room = liteRoom_(room);
  dev = String(dev || '');
  if (!/^[a-z0-9]{8,16}$/.test(dev)) throw new Error('기기 번호가 올바르지 않습니다.');
  const c = CacheService.getScriptCache(), got = c.getAll([liteKey_(room, 'meta'), liteKey_(room, 'ctl')]);
  const meta = got[liteKey_(room, 'meta')];
  if (!meta) return { t: Date.now(), closed: true };
  const d = data || {}, num = function (v, lo, hi) { const x = Math.round(Number(v) || 0); return Math.max(lo, Math.min(hi, x)); };
  const st = LITE_ST_.indexOf(String(d.st)) >= 0 ? String(d.st) : 'ready';
  const rec = { g: num(d.g, 0, 6), c: num(d.c, 0, 30), n: num(d.n, 0, 99), cnt: num(d.cnt, 0, 5000), best: num(d.best, 0, 5000),
    st: st, run: d.run === true, ctl: String(d.ctl || '').slice(0, 32), v: String(d.v || '').slice(0, 16), t: Date.now() };
  c.put(liteKey_(room, 'd_' + dev), JSON.stringify(rec), LITE_TTL_);
  const ids = liteDevList_(room);
  if (ids.indexOf(dev) < 0) {
    const lock = LockService.getScriptLock();
    if (lock.tryLock(5000)) {
      try {
        const now = liteDevList_(room);
        if (now.indexOf(dev) < 0 && now.length < 120) { now.push(dev); c.put(liteKey_(room, 'devs'), JSON.stringify(now), LITE_TTL_); }
      } finally { lock.releaseLock(); }
    }
  }
  const out = { t: rec.t, ctl: liteJson_(got[liteKey_(room, 'ctl')], null) };
  if (wantMeta) out.meta = liteJson_(meta, null);
  return out;
}

/* ---- 학생 방 (6판 · 학생 누구나) ----
 * 앱의 "카메라로 뛰기"로 받은 연결표(t)로 누구인지 확인하고, 4자리 방 번호로 친구들이 들어옴.
 * 큰 화면 없이 모두 판정기로 뛰고, 끝나면 각자 화면에 함께 뛴 결과. 기록은 rope_x_save(room=1) 로 승인 대기 */
function liteStu_(t) {
  if (!getCameraSettings_().enabled) throw new Error('카메라 판정기 사용이 꺼져 있습니다.');
  const raw = t ? CacheService.getScriptCache().get('CAM_' + String(t)) : null;
  if (!raw) throw new Error('연결이 만료됐어요. 앱에서 "카메라로 뛰기"를 다시 눌러 주세요.');
  const info = getStudentInfo(liteJson_(raw, {}).sid);
  if (!info) throw new Error('학생 정보를 찾을 수 없습니다.');
  return { g: Number(info.grade) || 0, c: Number(info.cls) || 0, n: Number(info.number) || 0, name: String(info.name || '').slice(0, 20) };
}
const LITE_MODE_ = { all: 40, '1v1': 2, '2v2': 4 };   // 학생 방 방식 → 들어올 수 있는 사람 수 (8판)
function liteStuAdd_(room, who) {   // 방 사람 명단 (학년-반-번호 → 이름) — 결과에 이름을 보이게
  const c = CacheService.getScriptCache(), k = liteKey_(room, 'ppl'), lock = LockService.getScriptLock();
  if (!lock.tryLock(5000)) throw new Error('잠시 뒤에 다시 해 주세요.');
  try {
    const p = liteJson_(c.get(k), {}), key = who.g + '-' + who.c + '-' + who.n;
    const meta = liteJson_(c.get(liteKey_(room, 'meta')), {}), cap = LITE_MODE_[meta.mode] || 40;
    if (!(key in p) && Object.keys(p).length >= cap) throw new Error(cap < 40 ? '방이 꽉 찼어요 (' + (meta.mode === '1v1' ? '1대1' : '2대2') + '는 ' + cap + '명까지). 다른 방에 들어가거나 방을 만들어요.' : '방이 꽉 찼어요 (40명까지).');
    p[key] = who.name; c.put(k, JSON.stringify(p), LITE_TTL_);
  } finally { lock.releaseLock(); }
}
function liteStuOpen(t, opt) {
  const who = liteStu_(t), c = CacheService.getScriptCache(), hk = 'JL_host_' + String(t);
  const mode = opt && LITE_MODE_[opt.mode] ? String(opt.mode) : 'all';
  const prev = liteJson_(c.get(hk), null), pm = prev && prev.room ? liteJson_(c.get(liteKey_(prev.room, 'meta')), null) : null;
  if (pm) {   // 이미 연 방 — 방식만 새로 고른 것으로
    if (pm.mode !== mode) { pm.mode = mode; c.put(liteKey_(prev.room, 'meta'), JSON.stringify(pm), LITE_TTL_); }
    return { room: prev.room, owner: prev.owner, code: prev.code, mode: mode, t: Date.now() };
  }
  let code = '';
  for (let i = 0; i < 30 && !code; i++) { const k = String(1000 + Math.floor(Math.random() * 9000)); if (!c.get('JL_code_' + k)) code = k; }
  if (!code) throw new Error('지금은 열린 방이 너무 많아요. 잠시 뒤에 다시 해 주세요.');
  const room = 'S' + Utilities.getUuid().replace(/-/g, ''), owner = Utilities.getUuid().replace(/-/g, '');
  const put = {};
  put[liteKey_(room, 'own')] = owner;
  put[liteKey_(room, 'meta')] = JSON.stringify({ at: Date.now(), g: who.g, c: who.c, max: 60, stu: 1, code: code, host: who.name, mode: mode });
  put[liteKey_(room, 'ctl')] = JSON.stringify({ ph: 'open' });
  put[liteKey_(room, 'devs')] = '[]';
  put['JL_code_' + code] = room;
  put[hk] = JSON.stringify({ room: room, owner: owner, code: code });
  c.putAll(put, LITE_TTL_);
  liteStuAdd_(room, who);
  return { room: room, owner: owner, code: code, mode: mode, t: Date.now() };
}
function liteStuJoin(t, code) {
  const who = liteStu_(t), c = CacheService.getScriptCache();
  code = String(code || '').replace(/\D/g, '');
  const room = /^\d{4}$/.test(code) ? c.get('JL_code_' + code) : null;
  if (!room || !c.get(liteKey_(room, 'meta'))) throw new Error('그 방 번호를 찾지 못했어요. 번호를 다시 확인해 주세요.');
  liteStuAdd_(room, who);
  return { room: room, code: code, t: Date.now() };
}
function liteStuBoard(room) {   // 방 사람들 이름과 각자 상태·횟수 (학생 방만)
  room = liteRoom_(room);
  const c = CacheService.getScriptCache(), got = c.getAll([liteKey_(room, 'meta'), liteKey_(room, 'ctl'), liteKey_(room, 'ppl')]);
  const meta = liteJson_(got[liteKey_(room, 'meta')], null);
  if (!meta) return { t: Date.now(), closed: true };
  if (!meta.stu) throw new Error('학생 방이 아닙니다.');
  const ppl = liteJson_(got[liteKey_(room, 'ppl')], {}), devs = liteDevs_(room), now = Date.now(), list = [];
  Object.keys(devs).forEach(function (k) {
    const d = devs[k]; if (!d) return;
    const key = d.g + '-' + d.c + '-' + d.n; if (!(key in ppl)) return;
    list.push({ k: key, name: ppl[key], cnt: d.cnt, best: d.best, run: d.run, ctl: d.ctl, st: now - (d.t || 0) > 30000 ? 'off' : d.st });
  });
  return { t: now, ppl: ppl, devs: list, ctl: liteJson_(got[liteKey_(room, 'ctl')], null), host: meta.host, code: meta.code, mode: meta.mode || 'all', cap: LITE_MODE_[meta.mode] || 40 };
}
function liteStuLeave(t, room) {   // 친구가 나가면 명단에서 빼서 1대1·2대2 자리를 비움 (8판). 방장은 liteCloseRoom
  const who = liteStu_(t); room = liteRoom_(room);
  const c = CacheService.getScriptCache(), k = liteKey_(room, 'ppl'), lock = LockService.getScriptLock();
  if (!c.get(liteKey_(room, 'meta'))) return { t: Date.now() };
  if (!lock.tryLock(5000)) throw new Error('잠시 뒤에 다시 해 주세요.');
  try {
    const p = liteJson_(c.get(k), {}), key = who.g + '-' + who.c + '-' + who.n;
    if (key in p) { delete p[key]; c.put(k, JSON.stringify(p), LITE_TTL_); }
  } finally { lock.releaseLock(); }
  return { t: Date.now() };
}
