/**
 * Validators — client-side form validation (Giai đoạn 5).
 *
 * Mỗi function trả null nếu OK, error message string nếu fail.
 * Public API:
 *   Validators.email(v)
 *   Validators.password(v)        — mirror backend policy
 *   Validators.phone(v)           — VN format
 *   Validators.required(v)
 *   Validators.minLength(v, n)
 *   Validators.match(v, otherVal)
 *   Validators.bindForm(formEl, rules)  — auto-bind submit handler
 */
(function (global) {
  // ---------------------------------------------------------------------------
  // Individual validators
  // ---------------------------------------------------------------------------
  function required(v) {
    if (v == null || String(v).trim() === "") return "Không được bỏ trống";
    return null;
  }

  function email(v) {
    if (!v) return null;  // Empty = OK (let `required` handle)
    const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    if (!re.test(String(v).trim())) return "Email không hợp lệ";
    return null;
  }

  function password(v) {
    if (!v) return null;
    if (v.length < 8) return "Mật khẩu phải >= 8 ký tự";
    if (v.length > 72) return "Mật khẩu không được quá 72 ký tự";
    if (!/[A-Z]/.test(v)) return "Cần ít nhất 1 chữ HOA (A-Z)";
    if (!/[a-z]/.test(v)) return "Cần ít nhất 1 chữ thường (a-z)";
    if (!/\d/.test(v)) return "Cần ít nhất 1 chữ số (0-9)";
    if (!/[!@#$%^&*(),.?":{}|<>_\-+=\[\]\\/`~';]/.test(v))
      return "Cần ít nhất 1 ký tự đặc biệt (!@#$%^&*...)";
    return null;
  }

  function phone(v) {
    if (!v) return null;
    const re = /^0\d{9,10}$/;   // VN: 10-11 digits, leading 0
    if (!re.test(String(v).replace(/\s+/g, "")))
      return "Số điện thoại không hợp lệ (vd. 0901234567)";
    return null;
  }

  function minLength(v, n) {
    if (!v) return null;
    if (v.length < n) return `Phải có ít nhất ${n} ký tự`;
    return null;
  }

  function match(v, otherVal, msg) {
    if (v !== otherVal) return msg || "Không khớp";
    return null;
  }

  // ---------------------------------------------------------------------------
  // bindForm — auto inline error display
  //
  // Usage:
  //   Validators.bindForm(formEl, {
  //     email: ["required", "email"],
  //     password: ["required", "password"],
  //     confirm: ["required", { type: "match", field: "password" }],
  //   });
  //
  // Form HTML cần `<div class="form-error" data-err="email">` cho mỗi field.
  // ---------------------------------------------------------------------------
  function bindForm(formEl, rules, opts = {}) {
    if (!formEl) return;

    function clearErrors() {
      formEl.querySelectorAll(".form-error").forEach(el => {
        el.textContent = "";
        el.classList.remove("show");
      });
    }

    function showErr(field, msg) {
      const el = formEl.querySelector(`[data-err="${field}"]`);
      if (el) {
        el.textContent = msg;
        el.classList.add("show");
      }
      const input = formEl.querySelector(`[name="${field}"]`);
      if (input) input.classList.add("input-invalid");
    }

    function validate(formData) {
      let firstErr = null;
      for (const [field, ruleList] of Object.entries(rules)) {
        const value = formData.get(field);
        for (const rule of ruleList) {
          let err = null;
          if (rule === "required") err = required(value);
          else if (rule === "email") err = email(value);
          else if (rule === "password") err = password(value);
          else if (rule === "phone") err = phone(value);
          else if (typeof rule === "object") {
            if (rule.type === "minLength") err = minLength(value, rule.n);
            else if (rule.type === "match") {
              const other = formData.get(rule.field);
              err = match(value, other, rule.message);
            }
          }
          if (err) {
            showErr(field, err);
            if (!firstErr) firstErr = field;
            break;
          }
        }
      }
      return firstErr;
    }

    formEl.addEventListener("submit", (e) => {
      clearErrors();
      const fd = new FormData(formEl);
      const firstErr = validate(fd);
      if (firstErr) {
        e.preventDefault();
        e.stopPropagation();
        const focusEl = formEl.querySelector(`[name="${firstErr}"]`);
        if (focusEl) focusEl.focus();
        if (opts.onError) opts.onError(firstErr);
        return false;
      }
      // OK — let original submit handler take over
      formEl.querySelectorAll(".input-invalid").forEach(el => el.classList.remove("input-invalid"));
    }, { capture: true });

    // Clear error on input change
    formEl.addEventListener("input", (e) => {
      const target = e.target;
      if (target && target.name) {
        const errEl = formEl.querySelector(`[data-err="${target.name}"]`);
        if (errEl) {
          errEl.textContent = "";
          errEl.classList.remove("show");
        }
        target.classList.remove("input-invalid");
      }
    });
  }

  global.Validators = {
    required, email, password, phone, minLength, match, bindForm,
  };
})(window);
