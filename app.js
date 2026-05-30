const API_BASE = '';

document.addEventListener('DOMContentLoaded', () => {
    initTabs();
    initForms();
    loadStudents();
    loadTastings();
    loadPromotions();
    loadMonthlyRanking();
    loadTeaTypeStats();
    setDefaultDates();
});

function setDefaultDates() {
    const today = new Date().toISOString().split('T')[0];
    document.getElementById('joinDate').value = today;
    document.getElementById('tastingDate').value = today;
    document.getElementById('promotionDate').value = today;
}

function initTabs() {
    const tabBtns = document.querySelectorAll('.tab-btn');
    const tabContents = document.querySelectorAll('.tab-content');
    
    tabBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            const tabName = btn.dataset.tab;
            
            tabBtns.forEach(b => b.classList.remove('active'));
            tabContents.forEach(c => c.classList.remove('active'));
            
            btn.classList.add('active');
            document.getElementById(tabName).classList.add('active');
        });
    });
}

function initForms() {
    document.getElementById('studentForm').addEventListener('submit', handleStudentSubmit);
    document.getElementById('tastingForm').addEventListener('submit', handleTastingSubmit);
    document.getElementById('promotionForm').addEventListener('submit', handlePromotionSubmit);
    document.getElementById('statsTeaType').addEventListener('change', loadTeaTypeStats);
}

async function handleStudentSubmit(e) {
    e.preventDefault();
    
    const data = {
        nickname: document.getElementById('nickname').value,
        join_date: document.getElementById('joinDate').value,
        current_level: document.getElementById('currentLevel').value
    };
    
    await apiPost('/api/students', data);
    document.getElementById('studentForm').reset();
    setDefaultDates();
    loadStudents();
}

async function handleTastingSubmit(e) {
    e.preventDefault();
    
    const data = {
        student_id: parseInt(document.getElementById('tastingStudent').value),
        tea_name: document.getElementById('teaName').value,
        tea_type: document.getElementById('teaType').value,
        origin: document.getElementById('origin').value,
        brew_count: parseInt(document.getElementById('brewCount').value) || 1,
        aroma_score: parseInt(document.getElementById('aromaScore').value),
        color_score: parseInt(document.getElementById('colorScore').value),
        taste_score: parseInt(document.getElementById('tasteScore').value),
        remark: document.getElementById('remark').value,
        tasting_date: document.getElementById('tastingDate').value
    };
    
    await apiPost('/api/tea-tastings', data);
    document.getElementById('tastingForm').reset();
    setDefaultDates();
    loadTastings();
    loadMonthlyRanking();
    loadTeaTypeStats();
}

async function handlePromotionSubmit(e) {
    e.preventDefault();
    
    const data = {
        student_id: parseInt(document.getElementById('promotionStudent').value),
        level: document.getElementById('promotionLevel').value,
        teacher: document.getElementById('teacher').value,
        date: document.getElementById('promotionDate').value
    };
    
    await apiPost('/api/promotions', data);
    document.getElementById('promotionForm').reset();
    setDefaultDates();
    loadStudents();
    loadPromotions();
}

async function loadStudents() {
    const students = await apiGet('/api/students');
    renderStudentsTable(students);
    updateStudentSelects(students);
}

function renderStudentsTable(students) {
    const tbody = document.querySelector('#studentsTable tbody');
    
    if (students.length === 0) {
        tbody.innerHTML = '<tr><td colspan="4" class="empty-message">暂无学员数据</td></tr>';
        return;
    }
    
    tbody.innerHTML = students.map(s => `
        <tr>
            <td>${s.id}</td>
            <td>${s.nickname}</td>
            <td>${s.join_date}</td>
            <td><span class="level-badge">${s.current_level}</span></td>
        </tr>
    `).join('');
}

function updateStudentSelects(students) {
    const options = students.map(s => `<option value="${s.id}">${s.nickname} (${s.current_level})</option>`).join('');
    document.getElementById('tastingStudent').innerHTML = options;
    document.getElementById('promotionStudent').innerHTML = options;
}

async function loadTastings() {
    const tastings = await apiGet('/api/tea-tastings');
    renderTastingsTable(tastings);
}

function renderTastingsTable(tastings) {
    const tbody = document.querySelector('#tastingsTable tbody');
    
    if (tastings.length === 0) {
        tbody.innerHTML = '<tr><td colspan="10" class="empty-message">暂无品鉴记录</td></tr>';
        return;
    }
    
    tbody.innerHTML = tastings.map(t => `
        <tr>
            <td>${t.nickname}</td>
            <td>${t.tea_name}</td>
            <td>${t.tea_type}</td>
            <td>${t.origin || '-'}</td>
            <td>${t.brew_count}</td>
            <td>${'★'.repeat(t.aroma_score)}</td>
            <td>${'★'.repeat(t.color_score)}</td>
            <td>${'★'.repeat(t.taste_score)}</td>
            <td>${t.tasting_date}</td>
            <td>${t.remark || '-'}</td>
        </tr>
    `).join('');
}

async function loadPromotions() {
    const promotions = await apiGet('/api/promotions');
    renderPromotionsTable(promotions);
}

function renderPromotionsTable(promotions) {
    const tbody = document.querySelector('#promotionsTable tbody');
    
    if (promotions.length === 0) {
        tbody.innerHTML = '<tr><td colspan="4" class="empty-message">暂无晋升记录</td></tr>';
        return;
    }
    
    tbody.innerHTML = promotions.map(p => `
        <tr>
            <td>${p.nickname}</td>
            <td><span class="level-badge">${p.level}</span></td>
            <td>${p.teacher}</td>
            <td>${p.date}</td>
        </tr>
    `).join('');
}

async function loadMonthlyRanking() {
    const ranking = await apiGet('/api/ranking/monthly-tea');
    const container = document.getElementById('monthlyRanking');
    
    if (ranking.length === 0) {
        container.innerHTML = '<div class="empty-message">本月暂无品鉴数据</div>';
        return;
    }
    
    container.innerHTML = ranking.map((r, index) => `
        <div class="ranking-item">
            <div class="rank">${index + 1}</div>
            <div class="info">
                <div class="name">${r.nickname}</div>
                <div class="count">品鉴了 ${r.tea_count} 种不同茶品</div>
            </div>
        </div>
    `).join('');
}

async function loadTeaTypeStats() {
    const teaType = document.getElementById('statsTeaType').value;
    const url = teaType ? `/api/stats/tea-type-average?type=${encodeURIComponent(teaType)}` : '/api/stats/tea-type-average';
    const stats = await apiGet(url);
    const container = document.getElementById('teaTypeStats');
    
    if (stats.length === 0) {
        container.innerHTML = '<div class="empty-message">暂无统计数据</div>';
        return;
    }
    
    container.innerHTML = stats.map(s => `
        <div class="stat-card">
            <div class="tea-type">${s.tea_type}</div>
            <div class="scores">
                <div class="score-item">
                    <div class="score-value">${s.avg_aroma.toFixed(1)}</div>
                    <div class="score-label">香气</div>
                </div>
                <div class="score-item">
                    <div class="score-value">${s.avg_color.toFixed(1)}</div>
                    <div class="score-label">汤色</div>
                </div>
                <div class="score-item">
                    <div class="score-value">${s.avg_taste.toFixed(1)}</div>
                    <div class="score-label">滋味</div>
                </div>
                <div class="score-item">
                    <div class="score-value">${s.avg_total.toFixed(1)}</div>
                    <div class="score-label">综合</div>
                </div>
            </div>
        </div>
    `).join('');
}

async function apiGet(url) {
    try {
        const res = await fetch(API_BASE + url);
        return await res.json();
    } catch (e) {
        console.error('API GET Error:', e);
        return [];
    }
}

async function apiPost(url, data) {
    try {
        const res = await fetch(API_BASE + url, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        return await res.json();
    } catch (e) {
        console.error('API POST Error:', e);
        return {};
    }
}
