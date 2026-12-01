(() => {
    const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    const initializeAOS = (elements) => {
        if (!window.AOS || prefersReducedMotion) {
            return false;
        }

        elements.forEach((element, index) => {
            element.setAttribute("data-aos", "fade-up");
            element.setAttribute("data-aos-duration", "650");
            element.setAttribute("data-aos-delay", String((index % 4) * 70));
        });

        window.AOS.init({
            once: true,
            offset: 32,
            duration: 650,
            easing: "ease-out-cubic"
        });
        return true;
    };

    const initializeMotion = () => {
        const role = document.getElementById("id_role");
        const registrationPage = document.querySelector(".ws-auth-page--register");
        const roleGroups = document.querySelectorAll("[data-registration-role]");

        if (role && registrationPage) {
            const updateRegistrationRole = () => {
                roleGroups.forEach((group) => {
                    const visible = group.dataset.registrationRole === role.value;
                    group.hidden = !visible;
                    group.querySelectorAll("input, select, textarea").forEach((input) => {
                        input.disabled = !visible;
                    });
                });
                registrationPage.classList.toggle("ws-auth-page--company", role.value === "empresa");
                registrationPage.classList.toggle("ws-auth-page--driver", role.value === "repartidor");
            };
            role.addEventListener("change", updateRegistrationRole);
            updateRegistrationRole();
        }

        const elements = Array.from(document.querySelectorAll(
            "[data-motion], .ws-card, .ws-stat-card, .auth-card, .table-responsive, .ws-form-section, .ws-empty-state"
        ));
        elements.forEach((element) => element.setAttribute("data-motion", ""));

        if (!prefersReducedMotion && "IntersectionObserver" in window) {
            document.documentElement.classList.add("ws-motion-ready");
            elements.forEach((element, index) => {
                element.classList.add("ws-motion-pending");
                element.style.setProperty("--ws-motion-delay", `${(index % 5) * 65}ms`);
            });

            const observer = new IntersectionObserver((entries, activeObserver) => {
                entries.forEach((entry) => {
                    if (entry.isIntersecting) {
                        entry.target.classList.add("ws-motion-visible");
                        entry.target.classList.remove("ws-motion-pending");
                        activeObserver.unobserve(entry.target);
                    }
                });
            }, { threshold: 0.12, rootMargin: "0px 0px -24px 0px" });

            elements.forEach((element) => {
                observer.observe(element);
            });
        } else {
            elements.forEach((element) => element.classList.add("ws-motion-visible"));
        }

        initializeAOS(elements);

        const animateCount = (element) => {
            if (element.dataset.counted === "true") {
                return;
            }
            const target = Number(element.textContent.trim());
            if (!Number.isSafeInteger(target) || target < 0 || prefersReducedMotion) {
                element.dataset.counted = "true";
                return;
            }

            element.dataset.counted = "true";
            const duration = 850;
            const start = performance.now();
            const frame = (now) => {
                const progress = Math.min((now - start) / duration, 1);
                const eased = 1 - Math.pow(1 - progress, 3);
                element.textContent = String(Math.round(target * eased));
                if (progress < 1) {
                    window.requestAnimationFrame(frame);
                }
            };
            window.requestAnimationFrame(frame);
        };

        if ("IntersectionObserver" in window && !prefersReducedMotion) {
            const counters = new IntersectionObserver((entries, observer) => {
                entries.forEach((entry) => {
                    if (entry.isIntersecting) {
                        animateCount(entry.target);
                        observer.unobserve(entry.target);
                    }
                });
            }, { threshold: 0.6 });
            document.querySelectorAll("[data-countup]").forEach((counter) => counters.observe(counter));
        }

        document.addEventListener("click", (event) => {
            const target = event.target instanceof Element ? event.target : null;
            const passwordToggle = target && target.closest("[data-password-toggle]");
            if (passwordToggle) {
                const password = document.getElementById(passwordToggle.dataset.passwordToggle);
                if (password) {
                    const reveal = password.type === "password";
                    password.type = reveal ? "text" : "password";
                    passwordToggle.setAttribute("aria-pressed", String(reveal));
                    passwordToggle.setAttribute("aria-label", reveal ? "Ocultar contraseña" : "Mostrar contraseña");
                    passwordToggle.innerHTML = `<i class="bi ${reveal ? "bi-eye-slash" : "bi-eye"}"></i>`;
                }
                return;
            }

            const control = target && target.closest("a.btn, button.btn, .ws-admin-action, .ws-dashboard-link");
            if (!control || prefersReducedMotion) {
                return;
            }

            control.classList.remove("ws-js-pressed");
            window.requestAnimationFrame(() => control.classList.add("ws-js-pressed"));
            window.setTimeout(() => control.classList.remove("ws-js-pressed"), 180);
        });
    };

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", initializeMotion, { once: true });
    } else {
        initializeMotion();
    }
})();
