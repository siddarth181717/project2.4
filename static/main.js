const BASE_URL = resolveApiBaseUrl();
const CERTIFICATE_SESSION_KEY = "activeCertificate";

const PLAY_ICON = `
<svg class="mod-icon" xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none"
    stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <circle cx="12" cy="12" r="10"></circle>
    <polygon points="10 8 16 12 10 16 10 8"></polygon>
</svg>`;

const CHECK_ICON = `
<svg class="mod-icon" xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none"
    stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="M9 12l2 2 4-4"></path>
    <circle cx="12" cy="12" r="10"></circle>
</svg>`;

const state = {
    user: null,
    currentCourse: "",
    courses: [],
    progress: [],
    stats: null,
    captcha: {
        login: null,
        register: null
    },
    auth: {
        registerOtpSent: false,
        resetOtpSent: false,
        providers: []
    }
};

const dom = {};

document.addEventListener("DOMContentLoaded", initializeApp);

function resolveApiBaseUrl() {
    const configuredBaseUrl = (window.EDULEAP_API_BASE_URL || "").trim();
    if (configuredBaseUrl) {
        return configuredBaseUrl.replace(/\/$/, "");
    }

    if (["127.0.0.1", "localhost"].includes(window.location.hostname) && window.location.port && window.location.port !== "5000") {
        return `${window.location.protocol}//${window.location.hostname}:5000`;
    }

    return "";
}

function consumeAuthRedirectState() {
    const params = new URLSearchParams(window.location.search);
    const authError = params.get("auth_error");
    const authSuccess = params.get("auth_success");

    if (!authError && !authSuccess) return;

    if (authError) {
        setAuthStatus(decodeURIComponent(authError));
    } else if (authSuccess) {
        setAuthStatus(`Signed in with ${decodeURIComponent(authSuccess)}.`, "success");
    }

    const cleanUrl = `${window.location.pathname}${window.location.hash || ""}`;
    window.history.replaceState({}, document.title, cleanUrl);
}

async function loadAuthProviders() {
    if (!dom.socialAuthButtons || !dom.socialAuthStatus) return;

    try {
        const data = await apiJson("/api/auth/providers", {}, { allowUnauthorized: true, showAuthOn401: false });
        state.auth.providers = data.providers || [];
        renderAuthProviders(state.auth.providers);

        const notes = [];
        if (data.email_delivery_mode === "preview") {
            notes.push("Email OTP is in preview mode locally. Add SMTP settings for real mailbox delivery.");
        } else if (!data.email_otp_enabled) {
            notes.push("Email OTP is disabled until SMTP is configured on the backend.");
        } else {
            notes.push("Email sign-up uses OTP verification before the account is activated.");
        }
        if (!state.auth.providers.length) {
            notes.push("Google and Microsoft sign-in appear here after OAuth client keys are configured.");
        }
        dom.socialAuthStatus.textContent = notes.join(" ");
    } catch (error) {
        dom.socialAuthStatus.textContent = error.message || "Unable to load sign-in providers.";
    }
}

function renderAuthProviders(providers) {
    if (!dom.socialAuthButtons) return;

    if (!providers.length) {
        dom.socialAuthButtons.innerHTML = "";
        return;
    }

    dom.socialAuthButtons.innerHTML = providers.map((provider) => `
        <button type="button" class="social-auth-btn" data-provider-url="${escapeHtml(provider.url)}">
            ${escapeHtml(provider.label)}
        </button>
    `).join("");

    dom.socialAuthButtons.querySelectorAll(".social-auth-btn").forEach((button) => {
        button.addEventListener("click", () => {
            const url = button.dataset.providerUrl;
            if (!url) return;
            window.location.href = `${BASE_URL}${url}`;
        });
    });
}

async function initializeApp() {
    cacheDom();
    bindEvents();
    syncOtpUi();
    restoreTheme();
    refreshIcons();
    restoreCertificateModal();
    consumeAuthRedirectState();
    await loadAuthProviders();
    try {
        await checkSession();
    } catch (error) {
        showAuthShell();
        setAuthStatus(error.message || "Unable to connect to the backend");
    }
}

function cacheDom() {
    dom.authShell = document.getElementById("authShell");
    dom.appShell = document.getElementById("appShell");
    dom.loginForm = document.getElementById("loginForm");
    dom.registerForm = document.getElementById("registerForm");
    dom.authStatus = document.getElementById("authStatus");
    dom.socialAuthButtons = document.getElementById("socialAuthButtons");
    dom.socialAuthStatus = document.getElementById("socialAuthStatus");
    dom.loginTab = document.getElementById("loginTab");
    dom.registerTab = document.getElementById("registerTab");
    dom.loginPassword = document.getElementById("loginPassword");
    dom.registerPassword = document.getElementById("registerPassword");
    dom.passwordToggles = document.querySelectorAll(".password-toggle");
    dom.startResetPasswordButton = document.getElementById("startResetPasswordButton");
    dom.verifyResetPasswordButton = document.getElementById("verifyResetPasswordButton");
    dom.resetOtpGroup = document.getElementById("resetOtpGroup");
    dom.resetOtpCode = document.getElementById("resetOtpCode");
    dom.loginCaptchaPrompt = document.getElementById("loginCaptchaPrompt");
    dom.loginCaptchaToken = document.getElementById("loginCaptchaToken");
    dom.loginCaptchaAnswer = document.getElementById("loginCaptchaAnswer");
    dom.loginCaptchaRefresh = document.getElementById("loginCaptchaRefresh");
    dom.registerCaptchaPrompt = document.getElementById("registerCaptchaPrompt");
    dom.registerCaptchaToken = document.getElementById("registerCaptchaToken");
    dom.registerCaptchaAnswer = document.getElementById("registerCaptchaAnswer");
    dom.registerCaptchaRefresh = document.getElementById("registerCaptchaRefresh");
    dom.sendRegisterOtpButton = document.getElementById("sendRegisterOtpButton");
    dom.verifyRegisterOtpButton = document.getElementById("verifyRegisterOtpButton");
    dom.registerOtpGroup = document.getElementById("registerOtpGroup");
    dom.registerOtpCode = document.getElementById("registerOtpCode");
    dom.welcome = document.getElementById("welcome");
    dom.profileName = document.getElementById("profileName");
    dom.themeIcon = document.getElementById("themeIcon");
    dom.dashboardCoursesGrid = document.getElementById("dashboardCoursesGrid");
    dom.coursesList = document.getElementById("coursesList");
    dom.coursesCountBadge = document.getElementById("coursesCountBadge");
    dom.coursesCountLabel = document.getElementById("coursesCountLabel");
    dom.statHoursToday = document.getElementById("statHoursToday");
    dom.statCoursesDone = document.getElementById("statCoursesDone");
    dom.statModulesDone = document.getElementById("statModulesDone");
    dom.statCompletionRate = document.getElementById("statCompletionRate");
    dom.progressSummary = document.getElementById("progressSummary");
    dom.progressContent = document.getElementById("progressContent");
    dom.progressOverviewBadge = document.getElementById("progressOverviewBadge");
    dom.profileDropdown = document.getElementById("profileDropdown");
    dom.settingsProfileForm = document.getElementById("settingsProfileForm");
    dom.settingsNameInput = document.getElementById("settingsNameInput");
    dom.settingsEmailInput = document.getElementById("settingsEmailInput");
    dom.settingsStatus = document.getElementById("settingsStatus");
    dom.settingsThemeButton = document.getElementById("settingsThemeButton");
    dom.videoModal = document.getElementById("videoModal");
    dom.videoPlayer = document.getElementById("videoPlayer");
    dom.modalTitle = document.getElementById("modalTitle");
    dom.playlistSearchInput = document.getElementById("playlistSearchInput");
    dom.lecturesList = document.getElementById("lecturesList");
    dom.certificateModal = document.getElementById("certificateModal");
    dom.certificateContent = document.querySelector(".certificate-modal-content");
    dom.certCourseName = document.getElementById("certCourseName");
    dom.certDate = document.getElementById("certDate");
    dom.certDownloadArea = document.getElementById("certDownloadArea");
}

function bindEvents() {
    dom.loginForm?.addEventListener("submit", handleLogin);
    dom.registerForm?.addEventListener("submit", handleRegisterVerify);
    dom.loginTab?.addEventListener("click", () => setAuthMode("login"));
    dom.registerTab?.addEventListener("click", () => setAuthMode("register"));
    dom.startResetPasswordButton?.addEventListener("click", handlePasswordResetStart);
    dom.verifyResetPasswordButton?.addEventListener("click", handlePasswordResetVerify);
    dom.loginCaptchaRefresh?.addEventListener("click", () => loadCaptcha("login"));
    dom.registerCaptchaRefresh?.addEventListener("click", () => loadCaptcha("register"));
    dom.sendRegisterOtpButton?.addEventListener("click", handleRegisterStart);
    dom.settingsProfileForm?.addEventListener("submit", handleProfileSave);
    dom.settingsThemeButton?.addEventListener("click", toggleDarkMode);
    dom.passwordToggles?.forEach((button) => button.addEventListener("click", togglePasswordVisibility));
    dom.dashboardCoursesGrid?.addEventListener("click", handleCourseCardClick);
    dom.coursesList?.addEventListener("click", handleCourseCardClick);
    dom.lecturesList?.addEventListener("click", handlePlaylistClick);
    dom.playlistSearchInput?.addEventListener("input", filterPlaylists);
    dom.videoModal?.addEventListener("click", (event) => {
        if (event.target === dom.videoModal) closeVideoModal();
    });
    dom.certificateContent?.addEventListener("click", (event) => event.stopPropagation());
    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape" && dom.videoModal?.classList.contains("show")) {
            closeVideoModal();
        }
    });
    document.addEventListener("click", (event) => {
        if (!event.target.closest(".profile-group") && !event.target.closest("#profileDropdown")) {
            dom.profileDropdown?.classList.remove("show");
        }
    });
}

function restoreTheme() {
    if (localStorage.getItem("darkMode") === "true") {
        document.body.classList.add("dark");
    }
    syncThemeIcon();
    syncThemeButton();
}

function refreshIcons() {
    if (window.lucide) {
        lucide.createIcons();
    }
}

function syncThemeIcon() {
    if (!dom.themeIcon) return;
    dom.themeIcon.setAttribute("data-lucide", document.body.classList.contains("dark") ? "sun" : "moon");
}

function syncThemeButton() {
    if (!dom.settingsThemeButton) return;
    dom.settingsThemeButton.textContent = document.body.classList.contains("dark")
        ? "Switch to Light Mode"
        : "Switch to Dark Mode";
}

async function checkSession() {
    const data = await apiJson("/api/auth/session", {}, { allowUnauthorized: true, showAuthOn401: false });
    if (data?.authenticated && data.user) {
        await handleAuthenticatedUser(data.user);
        return;
    }
    showAuthShell();
}

async function loadCaptcha(mode) {
    const promptElement = mode === "login" ? dom.loginCaptchaPrompt : dom.registerCaptchaPrompt;
    const tokenElement = mode === "login" ? dom.loginCaptchaToken : dom.registerCaptchaToken;
    const answerElement = mode === "login" ? dom.loginCaptchaAnswer : dom.registerCaptchaAnswer;

    if (!promptElement || !tokenElement || !answerElement) return;

    promptElement.textContent = "Loading CAPTCHA...";
    answerElement.value = "";

    try {
        const captcha = await apiJson("/api/auth/captcha", {}, { showAuthOn401: false });
        applyCaptcha(mode, captcha);
    } catch (error) {
        tokenElement.value = "";
        promptElement.textContent = "CAPTCHA unavailable";
        setAuthStatus(error.message || "Unable to load CAPTCHA");
    }
}

function applyCaptcha(mode, captcha) {
    const promptElement = mode === "login" ? dom.loginCaptchaPrompt : dom.registerCaptchaPrompt;
    const tokenElement = mode === "login" ? dom.loginCaptchaToken : dom.registerCaptchaToken;
    const answerElement = mode === "login" ? dom.loginCaptchaAnswer : dom.registerCaptchaAnswer;

    if (!promptElement || !tokenElement || !answerElement || !captcha) return;

    state.captcha[mode] = captcha;
    promptElement.textContent = captcha.prompt || "Solve the challenge";
    tokenElement.value = captcha.token || "";
    answerElement.value = "";
}

function resetFormSafely(form) {
    if (!form) return;
    HTMLFormElement.prototype.reset.call(form);
}

async function handleLogin(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const formData = new FormData(form);
    setAuthStatus("");
    try {
        const data = await apiJson("/api/auth/login", {
            method: "POST",
            body: JSON.stringify({
                email: formData.get("email"),
                password: formData.get("password"),
                captcha_token: formData.get("captcha_token"),
                captcha_answer: formData.get("captcha_answer")
            })
        });
        resetFormSafely(form);
        await handleAuthenticatedUser(data.user);
    } catch (error) {
        if (error.payload?.captcha) {
            applyCaptcha("login", error.payload.captcha);
        } else {
            await loadCaptcha("login");
        }
        const message = error.message === "Invalid email or password"
            ? "Invalid email or password. If you forgot it, use Reset Password below."
            : (error.message || "Login failed");
        setAuthStatus(message);
    }
}

async function handleRegisterStart() {
    if (!dom.registerForm) return;

    const formData = new FormData(dom.registerForm);
    setAuthStatus("");

    try {
        const data = await apiJson("/api/auth/register/start", {
            method: "POST",
            body: JSON.stringify({
                name: formData.get("name"),
                email: formData.get("email"),
                password: formData.get("password"),
                captcha_token: formData.get("captcha_token"),
                captcha_answer: formData.get("captcha_answer")
            })
        });
        state.auth.registerOtpSent = true;
        syncOtpUi();
        if (dom.registerOtpCode && data.otp_preview) dom.registerOtpCode.value = data.otp_preview;
        if (data.captcha) applyCaptcha("register", data.captcha);
        setAuthStatus(data.otp_preview ? `${data.message} OTP: ${data.otp_preview}` : data.message, "success");
    } catch (error) {
        if (error.payload?.captcha) {
            applyCaptcha("register", error.payload.captcha);
        } else {
            await loadCaptcha("register");
        }
        setAuthStatus(error.message || "Failed to send verification OTP");
    }
}

async function handleRegisterVerify(event) {
    event.preventDefault();
    const form = event.currentTarget || dom.registerForm;
    if (!form) return;

    const formData = new FormData(form);
    setAuthStatus("");

    try {
        const data = await apiJson("/api/auth/register/verify", {
            method: "POST",
            body: JSON.stringify({
                email: formData.get("email"),
                otp_code: formData.get("otp_code")
            })
        });
        resetFormSafely(form);
        state.auth.registerOtpSent = false;
        syncOtpUi();
        await handleAuthenticatedUser(data.user);
    } catch (error) {
        if (error.payload?.captcha) {
            applyCaptcha("register", error.payload.captcha);
        }
        setAuthStatus(error.message || "Sign up failed");
    }
}

async function handlePasswordResetStart() {
    if (!dom.loginForm) return;

    const formData = new FormData(dom.loginForm);
    setAuthStatus("");

    try {
        const data = await apiJson("/api/auth/password-reset/start", {
            method: "POST",
            body: JSON.stringify({
                email: formData.get("email"),
                password: formData.get("password"),
                captcha_token: formData.get("captcha_token"),
                captcha_answer: formData.get("captcha_answer")
            })
        });
        state.auth.resetOtpSent = true;
        syncOtpUi();
        if (dom.resetOtpCode && data.otp_preview) dom.resetOtpCode.value = data.otp_preview;
        if (data.captcha) applyCaptcha("login", data.captcha);
        setAuthStatus(data.otp_preview ? `${data.message} OTP: ${data.otp_preview}` : data.message, "success");
    } catch (error) {
        if (error.payload?.captcha) {
            applyCaptcha("login", error.payload.captcha);
        } else {
            await loadCaptcha("login");
        }
        setAuthStatus(error.message || "Failed to send reset OTP");
    }
}

async function handlePasswordResetVerify() {
    if (!dom.loginForm) return;

    const formData = new FormData(dom.loginForm);
    setAuthStatus("");

    try {
        const data = await apiJson("/api/auth/password-reset/verify", {
            method: "POST",
            body: JSON.stringify({
                email: formData.get("email"),
                otp_code: formData.get("otp_code")
            })
        });
        resetFormSafely(dom.loginForm);
        state.auth.resetOtpSent = false;
        syncOtpUi();
        await handleAuthenticatedUser(data.user);
    } catch (error) {
        setAuthStatus(error.message || "Password reset failed");
    }
}

function togglePasswordVisibility(event) {
    const button = event.currentTarget;
    const targetId = button.dataset.target;
    const input = targetId ? document.getElementById(targetId) : null;

    if (!input) return;

    const shouldShow = input.type === "password";
    input.type = shouldShow ? "text" : "password";
    button.textContent = shouldShow ? "Hide" : "Show";
}

function syncOtpUi() {
    dom.registerOtpGroup?.classList.toggle("hidden", !state.auth.registerOtpSent);
    dom.verifyRegisterOtpButton?.classList.toggle("hidden", !state.auth.registerOtpSent);
    dom.resetOtpGroup?.classList.toggle("hidden", !state.auth.resetOtpSent);
    dom.verifyResetPasswordButton?.classList.toggle("hidden", !state.auth.resetOtpSent);
}

async function handleAuthenticatedUser(user) {
    state.user = user;
    applyUser(user);
    showAppShell();
    await Promise.all([loadDashboard(), loadCourses(), loadProgress()]);
}

function applyUser(user) {
    if (dom.welcome) dom.welcome.textContent = `Welcome back, ${user.name}! (${user.points} XP)`;
    if (dom.profileName) dom.profileName.textContent = `${user.name} (${user.points} XP)`;
    renderSettings();
}

function setAuthMode(mode) {
    const isLogin = mode === "login";
    dom.loginForm?.classList.toggle("hidden", !isLogin);
    dom.registerForm?.classList.toggle("hidden", isLogin);
    dom.loginTab?.classList.toggle("active", isLogin);
    dom.registerTab?.classList.toggle("active", !isLogin);
    state.auth.registerOtpSent = false;
    state.auth.resetOtpSent = false;
    syncOtpUi();
    setAuthStatus("");
    void loadCaptcha(mode);
}

function setAuthStatus(message, type = "error") {
    if (!dom.authStatus) return;
    dom.authStatus.textContent = message;
    dom.authStatus.className = `auth-status ${message ? type : ""}`;
}

function showAuthShell(mode = "login") {
    dom.authShell?.classList.remove("hidden");
    dom.appShell?.classList.add("hidden");
    closeVideoModal();
    closeCertificateModal(false);
    state.auth.registerOtpSent = false;
    state.auth.resetOtpSent = false;
    syncOtpUi();
    setAuthMode(mode);
}

function showAppShell() {
    dom.authShell?.classList.add("hidden");
    dom.appShell?.classList.remove("hidden");
}

async function apiJson(path, options = {}, config = {}) {
    try {
        const response = await fetch(`${BASE_URL}${path}`, {
            method: options.method || "GET",
            headers: {
                "Content-Type": "application/json",
                ...(options.headers || {})
            },
            body: options.body,
            credentials: "include"
        });
        const raw = await response.text();
        let data = {};

        if (raw) {
            try {
                data = JSON.parse(raw);
            } catch {
                data = { error: raw };
            }
        }

        if (response.status === 401 && !config.allowUnauthorized) {
            if (config.showAuthOn401 !== false) showAuthShell("login");
            const error = new Error(data.error || "Please log in again");
            error.payload = data;
            throw error;
        }

        if (!response.ok && !config.allowUnauthorized) {
            if (response.status === 404 && path.startsWith("/api/") && !data.error) {
                const error = new Error("API route not found. Restart the Flask app and try again.");
                error.payload = data;
                throw error;
            }
            if (response.status === 405 && path.startsWith("/api/") && !data.error) {
                const error = new Error("API is not handling this request. If the frontend is hosted separately, set the backend URL in /static/config.js.");
                error.payload = data;
                throw error;
            }
            if (response.status >= 500) {
                const error = new Error("Server error while processing your request.");
                error.payload = data;
                throw error;
            }
            const error = new Error(data.error || `Request failed (${response.status})`);
            error.payload = data;
            throw error;
        }

        return data;
    } catch (error) {
        if (error instanceof TypeError) {
            throw new Error("Cannot reach the backend. Start the Flask server and try again.");
        }
        throw error;
    }
}

async function loadDashboard() {
    const [user, stats] = await Promise.all([
        apiJson("/api/user"),
        apiJson("/api/stats")
    ]);
    state.user = user;
    state.stats = stats;
    applyUser(user);
    renderDashboardStats();
    renderProgressSummary();
}

async function loadCourses() {
    state.courses = await apiJson("/api/courses");
    renderCoursesList(state.courses);
    renderDashboardCourses();
}

function renderCoursesList(courses) {
    if (!dom.coursesList) return;
    if (dom.coursesCountBadge) dom.coursesCountBadge.textContent = String(courses.length);
    if (dom.coursesCountLabel) dom.coursesCountLabel.textContent = `${courses.length} Courses`;
    const progressMap = new Map(state.progress.map((course) => [course.name, course]));
    dom.coursesList.innerHTML = courses.map((course) => `
        <div class="course-detailed-card theme-purple">
            <div class="card-visible-content">
                <div class="course-card-header">
                    <div class="course-card-copy">
                        <h3>${escapeHtml(course.name)}</h3>
                        <p>${escapeHtml(course.desc || "")}</p>
                    </div>
                </div>
            </div>
            <div class="card-expand-content">
                <div class="course-progress-inline">
                    <div class="prog-bar"><span class="prog-fill" style="width: ${getCoursePercent(progressMap.get(course.name))}%"></span></div>
                    <span class="progress-percent">${getCourseProgressLabel(progressMap.get(course.name))}</span>
                </div>
                <button class="btn-lime-small course-open-btn" data-course-name="${escapeHtml(course.name)}">Continue</button>
            </div>
        </div>
    `).join("");
}

async function loadProgress() {
    state.progress = await apiJson("/api/progress");
    renderProgressSummary();
    renderDashboardCourses();
    renderCoursesList(state.courses);
    if (dom.progressOverviewBadge) {
        const startedCourses = state.progress.filter((course) => course.watched > 0 || course.completed_course).length;
        dom.progressOverviewBadge.textContent = `${startedCourses} active tracks`;
    }
    if (!dom.progressContent) return;
    dom.progressContent.innerHTML = state.progress.map((course) => {
        const percent = getCoursePercent(course);
        return `
            <div class="progress-course-item">
                <div class="progress-header">
                    <h4>${escapeHtml(course.name)}</h4>
                    <span class="progress-badge">${course.completed_course ? "Completed" : `${course.watched}/${course.total} videos`}</span>
                </div>
                <div class="progress-bar-wrapper">
                    <div class="progress-bar"><span class="progress-fill" style="width: ${percent}%"></span></div>
                    <span class="progress-percent">${percent}% complete</span>
                </div>
            </div>
        `;
    }).join("");
}

function getCoursePercent(course) {
    if (!course?.total) return 0;
    return Math.round((course.watched / course.total) * 100);
}

function getCourseProgressLabel(course) {
    if (!course) return "Not started";
    if (course.completed_course) return "Completed";
    return `${getCoursePercent(course)}% complete`;
}

function renderDashboardStats() {
    if (!state.stats) return;
    if (dom.statHoursToday) dom.statHoursToday.textContent = `${state.stats.hours_week || 0}h`;
    if (dom.statCoursesDone) dom.statCoursesDone.textContent = String(state.stats.completed_courses || 0);
    if (dom.statModulesDone) dom.statModulesDone.textContent = String(state.stats.completed_modules || 0);
    if (dom.statCompletionRate) dom.statCompletionRate.textContent = `${state.stats.completion_rate || 0}%`;
}

function renderDashboardCourses() {
    if (!dom.dashboardCoursesGrid) return;

    const progressMap = new Map(state.progress.map((course) => [course.name, course]));
    const sortedCourses = [...state.courses].sort((left, right) => {
        return getCoursePercent(progressMap.get(right.name)) - getCoursePercent(progressMap.get(left.name));
    });
    const featured = (sortedCourses.length ? sortedCourses : state.progress).slice(0, 2);

    if (!featured.length) {
        dom.dashboardCoursesGrid.innerHTML = `
            <div class="course-mini-card theme-purple">
                <div class="course-info">
                    <strong>Your progress will appear here</strong>
                    <div class="prog-bar"><span class="prog-fill" style="width: 0%"></span></div>
                    <div class="course-details">
                        <p>Start a course to see live progress on your dashboard.</p>
                    </div>
                </div>
            </div>
        `;
        return;
    }

    dom.dashboardCoursesGrid.innerHTML = featured.map((course, index) => {
        const progress = progressMap.get(course.name) || course;
        const percent = getCoursePercent(progress);
        const themeClass = index % 2 === 0 ? "theme-purple" : "theme-blue";
        return `
            <div class="course-mini-card ${themeClass}">
                <div class="course-info">
                    <strong>${escapeHtml(course.name)}</strong>
                    <div class="prog-bar"><span class="prog-fill" style="width: ${percent}%"></span></div>
                    <div class="course-details">
                        <p>${escapeHtml(progress?.completed_course ? "Course completed. Great work." : (course.desc || "Continue where you left off."))}</p>
                        <button class="btn-lime-small course-open-btn" data-course-name="${escapeHtml(course.name)}">Continue</button>
                    </div>
                </div>
            </div>
        `;
    }).join("");
}

function renderProgressSummary() {
    if (!dom.progressSummary || !state.stats) return;

    const cards = [
        {
            title: `${state.stats.completed_courses || 0} Courses Completed`,
            detail: `Out of ${state.stats.total_courses || 0} total courses`,
            icon: "award",
            className: "staggered-1"
        },
        {
            title: `${state.stats.completed_modules || 0} Lessons Watched`,
            detail: `${state.stats.watched_minutes || 0} minutes of learning time`,
            icon: "play-circle",
            className: "staggered-2"
        },
        {
            title: `${state.stats.completion_rate || 0}% Overall Progress`,
            detail: `${state.stats.certificates || 0} certificates unlocked`,
            icon: "bar-chart-3",
            className: "staggered-3"
        }
    ];

    dom.progressSummary.innerHTML = cards.map((card) => `
        <div class="stat-widget ${card.className}">
            <i data-lucide="${card.icon}" class="widget-icon"></i>
            <strong>${escapeHtml(card.title)}</strong>
            <p>${escapeHtml(card.detail)}</p>
        </div>
    `).join("");
    refreshIcons();
}

function renderSettings() {
    if (!state.user) return;
    if (dom.settingsNameInput) dom.settingsNameInput.value = state.user.name || "";
    if (dom.settingsEmailInput) dom.settingsEmailInput.value = state.user.email || "";
}

function setSettingsStatus(message, type = "success") {
    if (!dom.settingsStatus) return;
    dom.settingsStatus.textContent = message;
    dom.settingsStatus.className = `settings-status ${message ? type : ""}`;
}

async function handleProfileSave(event) {
    event.preventDefault();
    if (!dom.settingsNameInput) return;
    setSettingsStatus("");

    try {
        const updatedUser = await apiJson("/api/user/profile", {
            method: "PATCH",
            body: JSON.stringify({ name: dom.settingsNameInput.value })
        });
        state.user = updatedUser;
        applyUser(updatedUser);
        setSettingsStatus("Profile updated successfully.");
    } catch (error) {
        setSettingsStatus(error.message || "Unable to update profile right now.", "error");
    }
}

function loadSettings() {
    setSettingsStatus("");
    renderSettings();
    syncThemeButton();
}

function handleCourseCardClick(event) {
    const button = event.target.closest(".course-open-btn");
    if (!button) return;
    openVideoModal(button.dataset.courseName || "");
}

async function openVideoModal(courseName) {
    state.currentCourse = courseName;
    if (dom.modalTitle) dom.modalTitle.textContent = courseName;
    if (dom.playlistSearchInput) dom.playlistSearchInput.value = "";
    if (dom.lecturesList) dom.lecturesList.innerHTML = '<li class="playlist-status">Loading modules...</li>';
    setModalState(dom.videoModal, true);

    const [videoData, modules] = await Promise.all([
        apiJson(`/api/course/${encodeURIComponent(courseName)}`),
        apiJson(`/api/course/${encodeURIComponent(courseName)}/modules`)
    ]);
    renderPlaylist(modules, videoData.video_url);
}

function closeVideoModal() {
    setModalState(dom.videoModal, false);
    if (dom.videoPlayer) {
        dom.videoPlayer.dataset.activeSrc = "";
        dom.videoPlayer.src = "about:blank";
    }
    if (dom.lecturesList) dom.lecturesList.innerHTML = "";
}

function renderPlaylist(modules, fallbackSource) {
    if (!dom.lecturesList) return;
    dom.lecturesList.innerHTML = modules.map((module, index) => `
        <li class="video-item ${module.completed ? "watched" : ""} ${index === 0 ? "active" : ""}"
            data-video-title="${escapeHtml(module.title)}"
            data-video-id="${escapeHtml(module.id || "")}">
            <div class="video-icon">${module.completed ? CHECK_ICON : PLAY_ICON}</div>
            <div class="video-info">
                <span class="video-title">${escapeHtml(module.title)}</span>
                <span class="video-duration">${escapeHtml(module.duration || "")}</span>
            </div>
        </li>
    `).join("");
    const firstVideo = modules.find((module) => module.id)?.id || fallbackSource;
    if (firstVideo) setVideoSrc(firstVideo, false);
}

function handlePlaylistClick(event) {
    const item = event.target.closest(".video-item");
    if (!item) return;
    dom.lecturesList?.querySelectorAll(".video-item").forEach((entry) => entry.classList.remove("active"));
    item.classList.add("active");
    playVideo(item.dataset.videoId || "");
    markAsWatched(item);
}

function playVideo(videoId) {
    if (!videoId) return;
    setVideoSrc(videoId, true);
}

function setVideoSrc(source, autoplay) {
    if (!dom.videoPlayer || !source) return;
    const embedId = source.includes("youtube.com/embed") ? source : `https://www.youtube.com/embed/${source}`;
    const url = new URL(embedId);
    url.searchParams.set("autoplay", autoplay ? "1" : "0");
    url.searchParams.set("rel", "0");
    url.searchParams.set("enablejsapi", "1");
    const nextSrc = url.toString();
    if (dom.videoPlayer.dataset.activeSrc === nextSrc) return;
    dom.videoPlayer.dataset.activeSrc = nextSrc;
    dom.videoPlayer.src = nextSrc;
}

async function markAsWatched(item) {
    if (item.classList.contains("watched")) return;
    item.classList.add("watched");
    const icon = item.querySelector(".video-icon");
    if (icon) icon.innerHTML = CHECK_ICON;
    const data = await apiJson("/api/complete-video", {
        method: "POST",
        body: JSON.stringify({
            course_name: state.currentCourse,
            video_name: item.dataset.videoTitle
        })
    });
    state.user.points = data.points;
    applyUser(state.user);
    await Promise.all([loadDashboard(), loadProgress()]);
}

async function completeCourse() {
    if (!state.currentCourse) return;
    const data = await apiJson("/api/complete-course", {
        method: "POST",
        body: JSON.stringify({ course_name: state.currentCourse })
    });
    state.user.points = data.points;
    applyUser(state.user);
    closeVideoModal();
    showCertificateModal(state.currentCourse);
    await Promise.all([loadDashboard(), loadProgress()]);
}

function showCertificateModal(courseName, savedDate = null) {
    const completedDate = savedDate || new Date().toLocaleDateString("en-US", {
        year: "numeric",
        month: "long",
        day: "numeric"
    });
    if (dom.certCourseName) dom.certCourseName.textContent = courseName;
    if (dom.certDate) dom.certDate.textContent = completedDate;
    setModalState(dom.certificateModal, true);
    persistCertificateState(courseName, completedDate);
}

function closeCertificateModal(navigate = true) {
    setModalState(dom.certificateModal, false);
    clearCertificateState();
    if (navigate) showPage("dashboard");
}

function persistCertificateState(courseName, completedDate) {
    sessionStorage.setItem(CERTIFICATE_SESSION_KEY, JSON.stringify({ courseName, completedDate }));
}

function restoreCertificateModal() {
    const saved = sessionStorage.getItem(CERTIFICATE_SESSION_KEY);
    if (!saved) return;
    try {
        const parsed = JSON.parse(saved);
        if (parsed?.courseName) showCertificateModal(parsed.courseName, parsed.completedDate);
    } catch {
        clearCertificateState();
    }
}

function clearCertificateState() {
    sessionStorage.removeItem(CERTIFICATE_SESSION_KEY);
}

function setModalState(modal, isOpen) {
    if (!modal) return;
    modal.classList.toggle("show", isOpen);
    const anyOpen = Array.from(document.querySelectorAll(".modal")).some((entry) => entry.classList.contains("show"));
    document.body.classList.toggle("modal-open", anyOpen);
}

function filterPlaylists() {
    const query = (dom.playlistSearchInput?.value || "").toLowerCase();
    dom.lecturesList?.querySelectorAll(".video-item").forEach((item) => {
        item.style.display = item.textContent.toLowerCase().includes(query) ? "flex" : "none";
    });
}

function showPage(pageId) {
    if (pageId === "trends") {
        alert(`${pageId.charAt(0).toUpperCase() + pageId.slice(1)} page coming soon!`);
        return;
    }
    document.querySelectorAll(".page").forEach((page) => page.classList.remove("active"));
    document.querySelectorAll(".nav-item").forEach((item) => item.classList.remove("active"));
    document.getElementById(pageId)?.classList.add("active");
    document.getElementById(`nav-${pageId}`)?.classList.add("active");
    if (pageId === "dashboard") loadDashboard();
    if (pageId === "courses") loadCourses();
    if (pageId === "progress") loadProgress();
    if (pageId === "settings") loadSettings();
}

function toggleDarkMode() {
    document.body.classList.toggle("dark");
    localStorage.setItem("darkMode", document.body.classList.contains("dark"));
    syncThemeIcon();
    syncThemeButton();
    refreshIcons();
}

function toggleProfile() {
    dom.profileDropdown?.classList.toggle("show");
}

async function logout() {
    await apiJson("/api/auth/logout", { method: "POST" }, { showAuthOn401: false });
    state.user = null;
    showAuthShell("login");
}

function downloadCertificate() {
    const courseName = dom.certCourseName?.textContent || "Course";
    const completedDate = dom.certDate?.textContent || "";
    const svg = `
    <svg width="800" height="600" xmlns="http://www.w3.org/2000/svg">
        <rect width="800" height="600" fill="#0d1b4d"/>
        <rect x="20" y="20" width="760" height="560" fill="none" stroke="#b6ff40" stroke-width="3"/>
        <text x="400" y="90" font-size="44" font-weight="bold" text-anchor="middle" fill="#b6ff40" font-family="Arial">
            Certificate of Completion
        </text>
        <text x="400" y="170" font-size="20" text-anchor="middle" fill="#ffffff" font-family="Arial">
            This is to certify that
        </text>
        <text x="400" y="250" font-size="30" font-weight="bold" text-anchor="middle" fill="#b6ff40" font-family="Georgia">
            ${escapeHtml(courseName)}
        </text>
        <text x="400" y="320" font-size="18" text-anchor="middle" fill="#ffffff" font-family="Arial">
            completed the course on ${escapeHtml(completedDate)}
        </text>
    </svg>`;
    const blob = new Blob([svg], { type: "image/svg+xml" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `EduLeap_Certificate_${courseName.replace(/\s+/g, "_")}.svg`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
}

function checkComplete() {
    const checked = document.querySelectorAll("#certView .topic-check:checked").length;
    dom.certDownloadArea?.classList.toggle("cert-hidden", checked < 3);
}

function escapeHtml(value) {
    return String(value).replace(/[&<>"']/g, (character) => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    }[character]));
}

Object.assign(window, {
    showPage,
    toggleDarkMode,
    toggleProfile,
    logout,
    openVideoModal,
    closeVideoModal,
    completeCourse,
    closeCertificateModal,
    downloadCertificate,
    checkComplete
});
