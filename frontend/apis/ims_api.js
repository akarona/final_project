/* IMS 데이터 통신 파일
   - 지금은 백엔드가 없어서 샘플 데이터를 브라우저(localStorage)에 저장해 사용한다.
   - 백엔드가 완성되면 imsApi 안의 함수 내용만 실제 API 호출(fetch)로 바꾼다. 화면 파일은 그대로 쓴다. */

const imsApi = (() => {
  const KEY = 'ims_sample_v1';

  // 화면에 보여줄 메시지와 HTTP 상태코드를 함께 담는 오류
  class ApiError extends Error {
    constructor(status, message) { super(message); this.status = status; }
  }

  /* ---------- 날짜 ---------- */
  const ymd = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
  const daysAgo = (n) => { const d = new Date(); d.setDate(d.getDate() - n); return ymd(d); };

  /* ---------- 재고 처리 규칙 ---------- */
  // 품목의 로트를 오래된 순서로 반환 (로트 코드가 날짜순이므로 코드로 정렬)
  const lotsOf = (db, itemIdx) => db.stocks
    .filter((s) => s.i_item_idx === itemIdx)
    .sort((a, b) => a.i_lot_cd.localeCompare(b.i_lot_cd));

  const availableOf = (db, itemIdx) => lotsOf(db, itemIdx).reduce((sum, s) => sum + s.on_hand - s.reserved, 0);

  // 입고: 새 로트를 만들고 이력을 남긴다
  function addInbound(db, date, itemIdx, qty) {
    const day = date.replaceAll('-', '');
    const no = db.stocks.filter((s) => s.i_lot_cd.startsWith(day)).length + 1;
    const lot = `${day}-${String(no).padStart(3, '0')}`;
    db.stocks.push({ i_item_idx: itemIdx, i_lot_cd: lot, on_hand: qty, reserved: 0 });
    db.history.push({ date, type: 'IN', i_item_idx: itemIdx, i_lot_cd: lot, qty });
  }

  // 예약: 주문의 모든 품목이 충분할 때만 오래된 로트부터 reserved를 늘린다
  function reserveOrder(db, order) {
    if (order.lines.some((l) => availableOf(db, l.i_item_idx) < l.qty)) return false;
    order.lines.forEach((l) => {
      let need = l.qty;
      lotsOf(db, l.i_item_idx).forEach((s) => {
        const take = Math.min(need, s.on_hand - s.reserved);
        s.reserved += take;
        need -= take;
      });
    });
    order.reserved_yn = 'Y';
    return true;
  }

  // 출고: 예약된 수량을 오래된 로트부터 on_hand, reserved에서 함께 뺀다 (선입선출)
  function shipOrder(db, order, date) {
    const picks = [];
    order.lines.forEach((l) => {
      let need = l.qty;
      lotsOf(db, l.i_item_idx).forEach((s) => {
        const take = Math.min(need, s.reserved);
        if (!take) return;
        picks.push({ i_item_idx: l.i_item_idx, i_lot_cd: s.i_lot_cd, before: s.on_hand, qty: take, after: s.on_hand - take });
        s.on_hand -= take;
        s.reserved -= take;
        need -= take;
      });
      if (need > 0) throw new ApiError(409, '예약된 재고가 부족해서 출고할 수 없습니다.');
    });
    picks.forEach((p) => db.history.push({ date, type: 'OUT', i_item_idx: p.i_item_idx, i_lot_cd: p.i_lot_cd, qty: p.qty }));
    order.status = '출고완료';
    order.ship_date = date;
    order.picks = picks;
    return picks;
  }

  /* ---------- 샘플 데이터 ---------- */
  function makeSample() {
    const db = { items: [], stocks: [], orders: [], history: [] };

    // [품목번호, 품목명, 단위, 안전재고]
    [[101, '27인치 모니터', 'EA', 10], [102, '라벨 용지', 'BOX', 10], [103, '배터리 팩', 'EA', 30],
     [104, '43인치 TV', 'EA', 5], [105, '프린터 헤드', 'EA', 8], [106, '전원 케이블', 'EA', 50],
     [107, '센서 모듈', 'EA', 40], [108, '제어 보드', 'EA', 15], [109, '알루미늄 케이스', 'EA', 20],
     [110, '포장 박스', 'BOX', 30], [111, 'USB 허브', 'EA', 20], [112, '무선 키보드', 'EA', 15],
    ].forEach(([i_item_idx, i_item_nm, unit, safety_qty]) => db.items.push({ i_item_idx, i_item_nm, unit, safety_qty }));

    // 입고: [며칠 전, 품목번호, 수량]
    const inbound = [[28, 101, 12], [26, 102, 10], [25, 103, 60], [24, 104, 8], [22, 105, 10], [20, 106, 120],
      [18, 107, 60], [17, 108, 20], [16, 109, 50], [13, 110, 40], [12, 102, 8], [11, 111, 45], [9, 101, 10],
      [8, 112, 30], [6, 103, 40], [5, 104, 6], [4, 106, 80], [3, 107, 50], [2, 110, 30], [1, 109, 20]];

    // CRM 주문: [주문번호, 주문일(며칠 전), 고객, [[품목번호, 수량]], 출고일(며칠 전, 없으면 출고 대기)]
    const orders = [
      [1001, 13, '한빛상사', [[101, 6], [106, 20]], 12],
      [1002, 10, '대성유통', [[102, 9]], 9],
      [1003, 8, '미래전자', [[103, 45], [107, 30]], 7],
      [1004, 6, '우진시스템', [[105, 4], [108, 8]], 5],
      [1005, 4, '한빛상사', [[110, 25], [109, 15]], 3],
      [1006, 2, '대성유통', [[106, 60], [111, 12]], 1],
      [1007, 2, '미래전자', [[101, 10], [112, 5]], null],
      [1008, 1, '우진시스템', [[103, 30], [106, 40]], null],
      [1009, 1, '가온테크', [[105, 3]], null],
      [1010, 0, '한빛상사', [[108, 20]], null], // 재고가 부족해 예약되지 않는 예시
      [1011, 0, '대성유통', [[104, 4], [107, 10]], null],
    ];

    // 오래된 날짜부터 입고 → 주문 예약 → 출고 순서로 실제 규칙을 적용해 재고를 만든다
    for (let day = 28; day >= 0; day--) {
      inbound.filter((r) => r[0] === day).forEach(([, item, qty]) => addInbound(db, daysAgo(day), item, qty));
      orders.filter((r) => r[1] === day).forEach(([c_order_idx, , customer, lines]) => {
        const order = {
          c_order_idx, customer, order_date: daysAgo(day), status: '출고대기', reserved_yn: 'N',
          lines: lines.map(([i_item_idx, qty]) => ({ i_item_idx, qty })),
        };
        reserveOrder(db, order);
        db.orders.push(order);
      });
      orders.filter((r) => r[4] === day).forEach(([no]) => shipOrder(db, db.orders.find((o) => o.c_order_idx === no), daysAgo(day)));
    }
    return db;
  }

  /* ---------- 저장소 ---------- */
  let memory = null; // localStorage를 쓸 수 없는 환경에서만 사용

  function load() {
    try {
      const saved = localStorage.getItem(KEY);
      if (saved) return JSON.parse(saved);
    } catch (e) { /* 저장소를 못 쓰거나 내용이 깨졌으면 아래에서 새로 만든다 */ }
    if (memory) return structuredClone(memory);
    const db = makeSample();
    save(db);
    return db;
  }

  function save(db) {
    try { localStorage.setItem(KEY, JSON.stringify(db)); } catch (e) { memory = structuredClone(db); }
  }

  /* ---------- 조회 결과 만들기 ---------- */
  // 품목에 전체 로트 합계와 미달 여부를 붙인다. 미달 기준: 가용수량 < 안전재고
  function withTotals(db, item) {
    const lots = lotsOf(db, item.i_item_idx);
    const on_hand = lots.reduce((sum, s) => sum + s.on_hand, 0);
    const reserved = lots.reduce((sum, s) => sum + s.reserved, 0);
    const available_qty = on_hand - reserved;
    return { ...item, on_hand, reserved, available_qty, low_yn: available_qty < item.safety_qty ? 'Y' : 'N' };
  }

  function checkItem(db, data, selfIdx) {
    const i_item_nm = String(data.i_item_nm ?? '').trim();
    const safety_qty = Number(data.safety_qty);
    if (!i_item_nm) throw new ApiError(422, '품목명을 입력해 주세요.');
    if (!['EA', 'BOX', 'KG'].includes(data.unit)) throw new ApiError(422, '단위를 선택해 주세요.');
    if (String(data.safety_qty ?? '').trim() === '' || !Number.isInteger(safety_qty) || safety_qty < 0) {
      throw new ApiError(422, '안전재고는 0 이상의 정수로 입력해 주세요.');
    }
    if (db.items.some((i) => i.i_item_idx !== selfIdx && i.i_item_nm.toLowerCase() === i_item_nm.toLowerCase())) {
      throw new ApiError(409, '이미 등록된 품목명입니다.');
    }
    return { i_item_nm, unit: data.unit, safety_qty };
  }

  /* ---------- 화면에서 부르는 함수 ---------- */
  return {
    // GET /api/ims/items
    async getItems() {
      const db = load();
      return db.items.map((i) => withTotals(db, i));
    },

    // POST /api/ims/items
    async createItem(data) {
      const db = load();
      const item = { i_item_idx: Math.max(100, ...db.items.map((i) => i.i_item_idx)) + 1, ...checkItem(db, data) };
      db.items.push(item);
      save(db);
      return item;
    },

    // PUT /api/ims/items/{i_item_idx}
    async updateItem(itemIdx, data) {
      const db = load();
      const item = db.items.find((i) => i.i_item_idx === itemIdx);
      if (!item) throw new ApiError(404, '품목을 찾을 수 없습니다.');
      Object.assign(item, checkItem(db, data, itemIdx));
      save(db);
      return item;
    },

    // GET /api/ims/stocks (수량이 남은 로트만)
    async getStocks() {
      const db = load();
      return db.items.flatMap((i) => lotsOf(db, i.i_item_idx))
        .filter((s) => s.on_hand > 0)
        .map((s) => ({ ...s, available_qty: s.on_hand - s.reserved }));
    },

    // GET /api/ims/stocks/alerts
    async getAlerts() {
      const db = load();
      return db.items.map((i) => withTotals(db, i)).filter((i) => i.low_yn === 'Y');
    },

    // CRM 주문 조회 (설계도의 ims_ext_client Mock에 해당. 주소는 아직 정해지지 않음)
    async getOrders() {
      return load().orders;
    },

    // 출고 대기 주문이 어느 로트에서 빠질지 미리 계산한다. 저장하지 않는다.
    // 실제 출고(POST /api/ims/stocks/outbound)는 CRM이 백엔드로 요청하므로 IMS 화면에는 없다.
    async previewOutbound(orderIdx) {
      const db = load();
      const order = db.orders.find((o) => o.c_order_idx === orderIdx);
      if (!order || order.status !== '출고대기' || order.reserved_yn !== 'Y') return [];
      return shipOrder(db, order, daysAgo(0));
    },

    // 입출고 이력 (설계도에 테이블과 API가 없음. 추가 여부 결정 필요)
    async getHistory() {
      return load().history;
    },

    // 샘플 데이터를 처음 상태로 되돌린다
    async resetSample() {
      save(makeSample());
    },

    daysAgo,
  };
})();
