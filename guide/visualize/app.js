// Spectra - feature flow simulation, in Vietnamese and English.
// Every text is written as L('tiếng Việt', 'English'); a plain string is the same in both (commands, real kit output).
// UI holds the page texts. FLOWS holds the steps of each way to run. A step: who (you | ai | stop | eng),
// zone (steps with the same zone are drawn inside one dashed box), title, sub (one line under the title in the flow),
// cmd (what you type; null = nothing to type), what (sentences), agents, out ({ real: true|false, text }).
// The language comes from ?lang=vi|en, then the last choice, then the browser language.
{
  const L = (vi, en) => ({ vi, en });

  const UI = {
    pageTitle: L('Mô phỏng một tính năng Spectra', 'Spectra: one feature, step by step'),
    h1: L('Một tính năng đi qua Spectra', 'One feature through Spectra'),
    tabs: L('Cách chạy', 'Ways to run'),
    flow: L('Các bước', 'Steps'),
    tabStep: L('Từng bước', 'Step by step'), tabStepSub: L('tính năng mới', 'new feature'),
    tabAuto: L('Tự động', 'Automatic'), tabAutoSub: L('vẫn dừng để duyệt', 'still stops for approval'),
    tabMvp: L('MVP', 'MVP'), tabMvpSub: L('cả app, duyệt một lần', 'whole app, approve once'),
    youType: L('Bạn gõ', 'You type'),
    happens: L('Chuyện gì xảy ra', 'What happens'),
    prev: L('← Trước', '← Back'), next: L('Tiếp →', 'Next →'),
    kitPrints: L('Kit in ra', 'The kit prints'), example: L('Ví dụ', 'Example'),
    noTypeAi: L('Không cần gõ: AI tự làm.', 'Nothing to type: the AI does it.'),
    noType: L('Không cần gõ lệnh.', 'No command to type.'),
    agent: L('Agent', 'Agents'),
    loop: L('↻ lặp lại cho từng tính năng trong mvp.md', '↻ repeats for each feature in mvp.md'),
    who: { you: L('Bạn', 'You'), ai: L('AI agent', 'AI agents'), stop: L('Bạn duyệt', 'You approve'), eng: L('Engine, GitHub', 'Engine, GitHub') },
    ifsTitle: L('Nếu có chuyện xảy ra giữa chừng', 'If something happens along the way'),
    ifAsk: L('AI dừng lại để hỏi bạn', 'The AI stops to ask you'),
    ifAskP: L('Khi spec mâu thuẫn, đụng tới tiền, pháp lý, bảo mật, hoặc sửa lỗi quá 3 vòng, AI dừng và ghi câu hỏi vào <code>report.md</code> của tính năng. Bạn trả lời ở đó rồi chạy tiếp.',
      'When the spec contradicts itself, touches money, legal or security, or a fix takes more than 3 rounds, the AI stops and writes the question in the feature\'s <code>report.md</code>. Answer it there, then run again.'),
    ifChange: L('Bạn đổi ý (thêm hoặc sửa yêu cầu)', 'You change your mind (add or change a requirement)'),
    ifChangeP: L('Sửa <code>spec.md</code> hoặc mockup rồi duyệt lại. AI cập nhật requirements, design, tasks theo phần đã đổi; các điểm dừng sau chỗ thay đổi quay lại để bạn duyệt.',
      'Edit <code>spec.md</code> or the mockups and approve again. The AI updates requirements, design and tasks for what changed; the stops after the change come back for you to approve.'),
    ifRestart: L('Đi sai hướng, muốn làm lại', 'Wrong direction, start over'),
    ifRestartP: L('Lần làm hiện tại được cất vào <code>attempts/1/</code> kèm lý do; spec quay về nháp để bạn sửa rồi duyệt lại.',
      'The current attempt is kept in <code>attempts/1/</code> with the reason; the spec goes back to draft so you can edit and approve it again.'),
    ifRestartCmd: L('spectra restart --reason "cần bảng lịch sử duyệt riêng"', 'spectra restart --reason "needs its own approval history table"'),
    ifCiRed: L('CI trên PR bị đỏ, hoặc bạn muốn sửa nhanh trên PR', 'CI is red on the PR, or you want a quick change on it'),
    ifCiRedP: L('Claude tự đọc log lỗi, sửa trên chính nhánh đó, tối đa 3 vòng rồi mới gọi người (<code>claude-ci-fix.yml</code>). Muốn sửa gì thì comment <code>@claude ...</code> trên PR. Tắt: <code>[ci].fix</code>, <code>[ci].mention</code> = false.',
      'Claude reads the failed logs and fixes it on the same branch, at most 3 rounds before it calls a person (<code>claude-ci-fix.yml</code>). For a change, comment <code>@claude ...</code> on the PR. Off: <code>[ci].fix</code>, <code>[ci].mention</code> = false.'),
    ifNoBrowser: L('Không có trình duyệt để so giao diện (CI, máy không có Node)', 'No browser to check the UI (CI, no Node)'),
    ifNoBrowserP: L('Bước so giao diện ghi <code>ui_check: skipped</code> kèm lý do vào <code>report.md</code> và PR; tính năng vẫn đi tiếp. Muốn tắt hẳn: <code>[ui].check = "off"</code>.',
      'The UI check records <code>ui_check: skipped</code> with the reason in <code>report.md</code> and the PR; the feature goes on. To turn it off: <code>[ui].check = "off"</code>.'),
    ifBug: L('Phát hiện một bug (tính năng đã có chạy sai)', 'You find a bug (a feature that exists works wrong)'),
    ifBugP: L('Bạn tự mở làn bug, kit không tự phát hiện bug. Duyệt plan xong, AI viết trước một test chứng minh bug (<code>spectra red</code>: verify phải fail); hook khóa test đó nên AI phải sửa code, không sửa test. PR mở thì hết khóa; test viết sai thì chỉ bạn mở khóa (<code>spectra unlock</code>). Chỉ cho bug rủi ro thấp: bug ở đăng nhập, phân quyền, thanh toán, dữ liệu hay một thay đổi yêu cầu thì đi <code>/spectra-specify</code>.',
      'You open the bug lane yourself; the kit does not detect bugs. After the plan is approved the AI first writes a test that shows the bug (<code>spectra red</code>: verify must fail); the hook locks that test, so the AI fixes the code, not the test. The lock ends when the PR opens; if the test is wrong, only you unlock it (<code>spectra unlock</code>). Low-risk bugs only: a bug in sign-in, permissions, payments or data, or a change of requirement, goes through <code>/spectra-specify</code>.'),
    ifSlices: L('Spec có chia Slices (tính năng lớn)', 'The spec has Slices (a big feature)'),
    ifSlicesP: L('Ở mọi cách chạy, AI làm xong slice 1 thì mở PR nháp và dừng để bạn dùng thử. Slice 1 ổn thì cho AI làm phần còn lại.',
      'In every way to run, the AI finishes slice 1, opens a draft PR and stops so you can try it. If slice 1 is fine, let the AI build the rest.'),
    note: L('Ví dụ: tính năng “Duyệt sản phẩm” trong Shop Admin. Khung “Kit in ra” là output thật khi chạy kit trên repo thử; khung “Ví dụ” là minh họa việc AI làm. Lệnh không cần ghi số: kit dùng tính năng đang làm.',
      'Example: the “Product approval” feature in Shop Admin. “The kit prints” boxes are real output from the kit on a test repo; “Example” boxes illustrate what the AI does. Commands need no number: the kit uses the active feature.'),
  };

  const AG = {
    spec: 'project-manager, system-architect, ux-designer',
    design: 'project-manager, ux-designer, system-architect, backend-lead',
    plan: 'backend-lead, frontend-lead, devops-engineer, qa-engineer, system-architect',
    build: 'backend-lead, frontend-lead, ux-designer, qa-engineer, code-reviewer, security-reviewer, verifier, project-manager, devops-engineer',
  };
  const OUT = {
    questions: { real: false, text: L(
      '1. Sản phẩm bị từ chối có được sửa rồi gửi duyệt lại không?\n2. Đang chờ duyệt thì nhân viên có được sửa không?\n3. Từ chối có bắt buộc nhập lý do không?',
      '1. Can a rejected product be edited and sent for approval again?\n2. Can staff edit a product while it waits for approval?\n3. Must a rejection have a reason?') },
    approveSpec: { real: true, text: 'Approved docs/features/0001-product-approval/spec.md (Huy).\nNext: /spectra-design 0001 or /spectra-run 0001' },
    design: { real: false, text: L(
      'requirements.md  AC-1..AC-5 dạng Given/When/Then\ndesign.md        PUT api/v1/products/{id}/approve | reject\n                 lỗi Product.ChangeStatus.CannotApproveOwnProduct\n                 DB: cột RejectReason, bảng PRODUCT_APPROVAL (sơ đồ ER)',
      'requirements.md  AC-1..AC-5 as Given/When/Then\ndesign.md        PUT api/v1/products/{id}/approve | reject\n                 error Product.ChangeStatus.CannotApproveOwnProduct\n                 DB: column RejectReason, table PRODUCT_APPROVAL (ER diagram)') },
    approveDesign: { real: true, text: 'Approved docs/features/0001-product-approval/requirements.md, docs/features/0001-product-approval/design.md (Huy).\nNext: /spectra-plan 0001 or /spectra-run 0001' },
    plan: { real: false, text: L(
      'T1 backend   migration RejectReason\nT2 backend   ChangeStatus; test trước cho từng mã lỗi\nT3 frontend  màn chờ duyệt theo mockup   (cần T2)\nT4 qa        test e2e duyệt và từ chối',
      'T1 backend   migration RejectReason\nT2 backend   ChangeStatus; tests first for each error code\nT3 frontend  approval queue screen from the mockup   (needs T2)\nT4 qa        e2e tests for approve and reject') },
    approvePlan: { real: true, text: 'Approved docs/features/0001-product-approval/tasks.md (Huy).\nNext: /spectra-build 0001 or /spectra-run 0001  (0/2 tasks)' },
    build: { real: false, text: L(
      'verify: pass (dotnet build && dotnet test)\nUI check: màn chờ duyệt khác mockup 1 chỗ (Important) → đã sửa; ảnh trong screens/\nAC-1..AC-5 pass   review: 1 Important → đã sửa\nRelease: chạy migration, deploy API rồi web; rollback: revert migration',
      'verify: pass (dotnet build && dotnet test)\nUI check: approval queue differs from the mockup in 1 place (Important) → fixed; screenshots in screens/\nAC-1..AC-5 pass   review: 1 Important → fixed\nRelease: run the migration, deploy the API then the web; rollback: revert the migration') },
    pr: { real: false, text: 'feat(0001): product approval\nchecks: spectra-gate ✓ verify ✓ secrets ✓ sast ✓   auto-merge: on' },
    mvpList: { real: false, text: L(
      'docs/features/mvp.md\n  1. 0001-login - đăng nhập, vai trò\n  2. 0002-products - tạo, sửa, danh sách sản phẩm\n  3. 0003-product-approval - duyệt / từ chối (cần 0001, 0002)\n+ spec.md và mockup cho từng tính năng',
      'docs/features/mvp.md\n  1. 0001-login - sign-in, roles\n  2. 0002-products - create, edit, list products\n  3. 0003-product-approval - approve / reject (needs 0001, 0002)\n+ spec.md and mockups for each feature') },
    approveMvp: { real: true, text: 'MVP, in build order:\n  1. 0001-login  Login\n  2. 0002-products  Products\n  3. 0003-product-approval  Product approval\nApproved 3 spec(s) (Huy). Queue: 0001 -> 0002 -> 0003. No stops: each feature goes straight to its pull request.' },
    queue: { real: true, text: 'MVP queue: 1/3 merged, now 0002-products\n  0001  Login              merged\n  0002  Products           now\n  0003  Product approval' },
  };

  const ZONE_STEP = L('Trong Claude Code, bạn gõ từng giai đoạn', 'In Claude Code, you type each phase');
  const ZONE_MVP = L('/spectra-run chạy ngầm, từng tính năng một', '/spectra-run in the background, one feature at a time');

  const spec = { who: 'you', title: L('Viết spec cùng AI', 'Write the spec with the AI'), sub: '/spectra-specify',
    cmd: L('/spectra-specify <mô tả tính năng, dán ghi chú họp>', '/spectra-specify <describe the feature, paste meeting notes>'),
    what: [L('AI tạo spec.md, các agent đọc bản nháp và hỏi lại chỗ thiếu; ux-designer làm mockup HTML để bạn mở xem và góp ý.',
             'The AI creates spec.md, the agents read the draft and ask about what is missing; ux-designer makes HTML mockups for you to open and comment on.'),
           L('Bạn trả lời cho tới khi mục Open questions trống: còn câu hỏi thì kit không cho duyệt.',
             'You answer until Open questions is empty: while questions remain, the kit refuses the approval.')],
    agents: AG.spec, out: OUT.questions };
  const deploy = { who: 'you', title: L('PR tự merge, bạn deploy', 'The PR merges, you deploy'), sub: L('CI xanh → merge', 'CI green → merge'), cmd: null,
    what: [L('GitHub tự merge PR khi mọi check bắt buộc xanh.', 'GitHub merges the PR when every required check is green.'),
           L('Bạn đọc mục Decisions and assumptions trong PR (chỗ AI tự quyết), rồi deploy theo runbook trong report.md.',
             'Read Decisions and assumptions in the PR (where the AI decided on its own), then deploy with the runbook in report.md.')],
    out: OUT.pr };

  const FLOWS = {
    step: [
      spec,
      { who: 'stop', title: L('Duyệt spec', 'Approve the spec'), sub: 'spectra approve', cmd: 'spectra approve',
        what: [L('Kit kiểm tra spec, ghi tên người duyệt. Không kèm --run nên không có gì tự chạy: bạn quyết định lúc nào sang bước kế.',
                 'The kit checks the spec and records who approved it. Without --run nothing starts by itself: you decide when to go to the next step.')],
        out: OUT.approveSpec },
      { who: 'ai', zone: ZONE_STEP, title: 'Design', sub: '/spectra-design', cmd: '/spectra-design',
        what: [L('Các agent biến spec thành requirements.md (tiêu chí nghiệm thu) và design.md (API, phân quyền, sơ đồ). backend-lead thiết kế DB: bảng, migration và sơ đồ ER. Bạn xem trực tiếp.',
                 'The agents turn the spec into requirements.md (acceptance criteria) and design.md (API, permissions, diagrams). backend-lead designs the database: tables, migration and an ER diagram. You watch it happen.')],
        agents: AG.design, out: OUT.design },
      { who: 'stop', zone: ZONE_STEP, title: L('Dừng 1: duyệt design', 'Stop 1: approve the design'), sub: 'spectra approve design', cmd: 'spectra approve design',
        what: [L('PO đọc requirements.md: AI hiểu đúng nghiệp vụ chưa. Dev đọc design.md: API, sơ đồ DB, bảo mật.',
                 'The PO reads requirements.md: did the AI get the business right? A developer reads design.md: API, the database diagram, security.'),
               L('Sai ở đây sửa mất vài phút; để tới PR thì mất cả lần build.',
                 'A mistake caught here takes minutes to fix; caught at the PR, it costs a whole build.')],
        out: OUT.approveDesign },
      { who: 'ai', zone: ZONE_STEP, title: 'Plan', sub: '/spectra-plan', cmd: '/spectra-plan',
        what: [L('Các lead chia task theo vùng code (file, phụ thuộc, test viết trước), QA viết test plan, architect review plan.',
                 'The leads split the work into tasks by code area (files, dependencies, tests first), QA writes the test plan, the architect reviews the plan.')],
        agents: AG.plan, out: OUT.plan },
      { who: 'stop', zone: ZONE_STEP, title: L('Dừng 2: duyệt plan', 'Stop 2: approve the plan'), sub: 'spectra approve plan', cmd: 'spectra approve plan',
        what: [L('Dev xem cách chia task. Trước lần duyệt này, hook chặn mọi lần sửa code.',
                 'A developer checks how the work is split. Until this approval, a hook blocks every code edit.')],
        out: OUT.approvePlan },
      { who: 'ai', zone: ZONE_STEP, title: 'Build', sub: '/spectra-build', cmd: '/spectra-build',
        what: [L('Các lead code song song, test trước. Engine tự chạy build và test, ghi kết quả thật.',
                 'The leads code in parallel, tests first. The engine runs the build and tests itself and records the real result.'),
               L('UX designer mở app thật và mockup trên trình duyệt, chụp ảnh từng màn vào screens/ và so khác biệt; lệch quan trọng thì frontend sửa.',
                 'The UX designer opens the built app and the mockups in a browser, saves screenshots of each screen in screens/ and compares them; important differences are fixed by the frontend lead.'),
               L('QA kiểm từng tiêu chí, review code và bảo mật; lỗi thì sửa, tối đa 3 vòng. Sau đó release notes, runbook, mở PR.',
                 'QA checks each criterion, then code and security review; failures are fixed, up to 3 rounds. Then release notes, a runbook, and the PR.')],
        agents: AG.build, out: OUT.build },
      deploy,
    ],
    auto: [
      spec,
      { who: 'stop', title: L('Duyệt spec', 'Approve the spec'), sub: 'spectra approve --run', cmd: 'spectra approve --run',
        what: [L('Kèm --run: kit mở Claude Code chạy ngầm (claude -p "/spectra-run 1"), không có cửa sổ. Bạn làm việc khác; xem tiến độ bằng /spectra-status.',
                 'With --run the kit starts Claude Code in the background (claude -p "/spectra-run 1"), with no window. Do other work; check progress with /spectra-status.')],
        out: OUT.approveSpec },
      { who: 'ai', zone: L('Chạy ngầm lần 1: /spectra-run', 'Background run 1: /spectra-run'), title: 'Design', sub: L('phần việc của /spectra-design', 'the work of /spectra-design'), cmd: null,
        what: [L('/spectra-run làm đúng phần việc của /spectra-design với cùng các agent, rồi dừng ở điểm duyệt 1. Phiên chạy ngầm kết thúc.',
                 '/spectra-run does the work of /spectra-design with the same agents, then stops at stop 1. The background run ends.')],
        agents: AG.design, out: OUT.design },
      { who: 'stop', title: L('Dừng 1: duyệt design', 'Stop 1: approve the design'), sub: 'spectra approve design --run', cmd: 'spectra approve design --run',
        what: [L('PO đọc requirements.md, dev đọc design.md. Duyệt kèm --run mở phiên chạy ngầm mới.',
                 'The PO reads requirements.md, a developer reads design.md. Approving with --run starts a new background run.')],
        out: OUT.approveDesign },
      { who: 'ai', zone: L('Chạy ngầm lần 2: /spectra-run', 'Background run 2: /spectra-run'), title: 'Plan', sub: L('phần việc của /spectra-plan', 'the work of /spectra-plan'), cmd: null,
        what: [L('Các lead chia task, QA viết test plan, architect review; rồi dừng ở điểm duyệt 2.',
                 'The leads split the tasks, QA writes the test plan, the architect reviews; then it stops at stop 2.')],
        agents: AG.plan, out: OUT.plan },
      { who: 'stop', title: L('Dừng 2: duyệt plan', 'Stop 2: approve the plan'), sub: 'spectra approve plan --run', cmd: 'spectra approve plan --run',
        what: [L('Dev xem tasks.md. Duyệt kèm --run mở phiên chạy ngầm cuối.', 'A developer checks tasks.md. Approving with --run starts the last background run.')],
        out: OUT.approvePlan },
      { who: 'ai', zone: L('Chạy ngầm lần 3: /spectra-run', 'Background run 3: /spectra-run'), title: 'Build', sub: L('phần việc của /spectra-build', 'the work of /spectra-build'), cmd: null,
        what: [L('Code, verify, so giao diện với mockup trên trình duyệt, QA, review, sửa lỗi (tối đa 3 vòng), release notes, runbook, mở PR với auto-merge.',
                 'Code, verify, the UI checked against the mockups in a browser, QA, review, fixes (up to 3 rounds), release notes, runbook, and a PR with auto-merge.')],
        agents: AG.build, out: OUT.build },
      deploy,
    ],
    mvp: [
      { who: 'you', title: L('Mô tả cả app', 'Describe the whole app'), sub: '/spectra-specify --mvp',
        cmd: L('/spectra-specify --mvp <app làm gì, cho ai, các luồng chính>', '/spectra-specify --mvp <what the app does, for whom, the main flows>'),
        what: [L('Các agent hỏi bạn một lần cho cả app, tách thành các tính năng (nền trước: đăng nhập, rồi dữ liệu chính, rồi nghiệp vụ), xếp thứ tự.',
                 'The agents interview you once for the whole app and split it into features in order (foundations first: sign-in, then the main data, then the business flows).'),
               L('Bạn đồng ý danh sách thì AI viết mvp.md và spec, mockup cho từng tính năng.',
                 'Once you agree on the list, the AI writes mvp.md plus a spec and mockups for each feature.')],
        agents: AG.spec, out: OUT.mvpList },
      { who: 'stop', title: L('Duyệt cả MVP một lần', 'Approve the whole MVP once'), sub: 'spectra approve mvp --run --no-stops', cmd: 'spectra approve mvp --run --no-stops',
        what: [L('Kit kiểm tra mọi spec, liệt kê, hỏi lại một lần rồi duyệt hết và xếp hàng đợi theo thứ tự.',
                 'The kit checks every spec, lists them, asks you once, then approves them all and queues them in order.')],
        out: OUT.approveMvp },
      { who: 'ai', zone: ZONE_MVP, title: L('Tính năng kế: design, plan, build', 'Next feature: design, plan, build'), sub: L('không dừng giữa chừng', 'no stops in between'), cmd: null,
        what: [L('Mỗi tính năng đi qua design, plan, build với cùng các agent. Không có điểm dừng; engine tự kiểm plan theo policy.',
                 'Each feature goes through design, plan and build with the same agents. No stops; the engine checks the plan against the policy.')],
        agents: AG.build, out: OUT.build },
      { who: 'eng', zone: ZONE_MVP, title: L('PR của tính năng đó merge', 'That feature\'s PR merges'), sub: L('khi CI xanh', 'when CI is green'), cmd: null,
        what: [L('Mỗi tính năng một PR. Tính năng sau chỉ bắt đầu khi PR này đã merge, để xây trên code thật.',
                 'One PR per feature. The next feature starts only after this PR has merged, so it builds on the real code.')],
        out: OUT.pr },
      { who: 'eng', zone: ZONE_MVP, title: L('Hàng đợi sang tính năng tiếp', 'The queue moves to the next feature'), sub: L('lặp lại cho 0002, 0003 …', 'repeats for 0002, 0003 …'),
        cmd: L('spectra queue status   (chỉ để xem tiến độ)', 'spectra queue status   (only to see progress)'),
        what: [L('Engine chuyển sang tính năng kế, AI lấy code mới nhất rồi làm tiếp. Một tính năng bị kẹt thì hàng đợi chờ ở đó.',
                 'The engine moves to the next feature; the AI pulls the latest code and goes on. If a feature gets stuck, the queue waits there.')],
        out: OUT.queue },
      { who: 'you', title: L('Tất cả đã merge: bạn deploy', 'All merged: you deploy'), sub: L('runbook trong từng report.md', 'runbook in each report.md'), cmd: null,
        what: [L('Đọc PR của từng tính năng, rồi deploy theo runbook. Sau MVP, tính năng mới làm theo cách Từng bước.',
                 'Read each feature\'s PR, then deploy with the runbooks. After the MVP, new features go step by step.')],
        out: null },
    ],
  };

  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const store = {
    get() { try { return localStorage.getItem('spectra-viz-lang'); } catch { return null; } },
    set(v) { try { localStorage.setItem('spectra-viz-lang', v); } catch { /* storage off: keep it in memory */ } },
  };
  const pick = () => {
    const q = new URLSearchParams(location.search).get('lang');
    if (q === 'vi' || q === 'en') return q;
    const s = store.get();
    if (s === 'vi' || s === 'en') return s;
    return (navigator.language || '').toLowerCase().startsWith('vi') ? 'vi' : 'en';
  };
  let lang = pick();
  let mode = 'step';
  let i = 0;
  const t = (x) => (x && typeof x === 'object' && 'vi' in x ? x[lang] : x);

  function drawStatic() {
    document.documentElement.lang = lang;
    document.title = t(UI.pageTitle);
    document.querySelectorAll('[data-t]').forEach((el) => { el.textContent = t(UI[el.dataset.t]); });
    document.querySelectorAll('[data-t-html]').forEach((el) => { el.innerHTML = t(UI[el.dataset.tHtml]); }); // our own texts only
    $('tabs').setAttribute('aria-label', t(UI.tabs));
    $('flow').setAttribute('aria-label', t(UI.flow));
    document.querySelectorAll('#lang button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.lang === lang)));
  }

  function drawFlow() {
    const steps = FLOWS[mode];
    let html = '';
    let n = 0;
    while (n < steps.length) {
      const zone = steps[n].zone;
      let group = '';
      do {
        const x = steps[n];
        const cls = `${x.who}${n < i ? ' done' : ''}${n === i ? ' cur' : ''}${x.who === 'stop' ? ' stop' : ''}`;
        group += `<button type="button" class="step ${cls}" data-i="${n}" aria-current="${n === i ? 'step' : 'false'}">
          <span class="n">${n + 1}</span><span><b>${esc(t(x.title))}</b><em>${esc(t(x.sub))}</em></span></button>`;
        n++;
      } while (zone && n < steps.length && steps[n].zone === zone);
      if (zone) {
        const loop = mode === 'mvp' ? `<div class="loop">${esc(t(UI.loop))}</div>` : '';
        html += `<div class="zone"><span>${esc(t(zone))}</span>${group}${loop}</div>`;
      } else {
        html += group;
      }
    }
    $('flow').innerHTML = html;
  }

  function drawPanel() {
    const x = FLOWS[mode][i];
    const who = $('who');
    who.className = `who ${x.who}`;
    who.textContent = t(UI.who[x.who]);
    $('title').textContent = `${i + 1}. ${t(x.title)}`;
    const cmd = $('cmd');
    cmd.className = x.cmd ? 'cmd' : 'cmd none';
    cmd.textContent = x.cmd ? t(x.cmd) : t(x.who === 'ai' ? UI.noTypeAi : UI.noType);
    $('what').innerHTML = x.what.map((p) => `<p>${esc(t(p))}</p>`).join('');
    $('agents').textContent = x.agents ? `${t(UI.agent)}: ${x.agents}` : '';
    $('out-part').hidden = !x.out;
    if (x.out) {
      $('out-label').textContent = t(x.out.real ? UI.kitPrints : UI.example);
      $('out').textContent = t(x.out.text);
    }
    $('prev').disabled = i === 0;
    $('next').disabled = i === FLOWS[mode].length - 1;
  }

  const draw = () => { drawFlow(); drawPanel(); };
  const go = (n) => { i = Math.max(0, Math.min(FLOWS[mode].length - 1, n)); draw(); };

  $('lang').addEventListener('click', (e) => {
    const b = e.target.closest('button[data-lang]');
    if (!b || b.dataset.lang === lang) return;
    lang = b.dataset.lang;
    store.set(lang);
    drawStatic();
    draw();
  });
  $('tabs').addEventListener('click', (e) => {
    const b = e.target.closest('.tab');
    if (!b) return;
    mode = b.dataset.mode;
    document.querySelectorAll('.tab').forEach((x) => x.setAttribute('aria-selected', String(x === b)));
    go(0);
  });
  $('flow').addEventListener('click', (e) => { const b = e.target.closest('.step'); if (b) go(Number(b.dataset.i)); });
  $('next').addEventListener('click', () => go(i + 1));
  $('prev').addEventListener('click', () => go(i - 1));
  document.addEventListener('keydown', (e) => {
    if (e.target.closest('summary, #lang')) return;
    if (e.key === 'ArrowRight' || e.key === 'ArrowDown') { e.preventDefault(); go(i + 1); }
    if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') { e.preventDefault(); go(i - 1); }
  });
  drawStatic();
  draw();
}
