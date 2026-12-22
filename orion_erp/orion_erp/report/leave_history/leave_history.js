frappe.query_reports["Leave History"] = {
    filters: [
        { fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company" },
        { fieldname: "department", label: __("Department"), fieldtype: "Link", options: "Department" },
        { fieldname: "employee", label: __("Employee"), fieldtype: "Link", options: "Employee" },
        {
            fieldname: "status", label: __("Employee Status"), fieldtype: "Select",
            options: "\nActive\nInactive\nSuspended\nLeft", default: "Active",
        },
        { fieldname: "from_date", label: __("Leave From"), fieldtype: "Date" },
        { fieldname: "to_date", label: __("Leave To"), fieldtype: "Date" },
    ],

    formatter: function (value, row, column, data, default_formatter) {
        value = default_formatter(value, row, column, data);
        if (column.fieldname === "employee" && data && data.employee) {
            const id = frappe.utils.escape_html(data.employee);
            return `<a class="lh-emp" data-emp="${id}" style="cursor:pointer;font-weight:600;
                    text-decoration:underline;text-underline-offset:3px">${id}</a>`;
        }
        return value;
    },

    onload: function (report) {
        $(report.page.wrapper).off("click.lh").on("click.lh", ".lh-emp", function () {
            show_leave_history($(this).attr("data-emp"));
        });
    },
};

/* ---------- helpers ---------- */

function esc(v) {
    return frappe.utils.escape_html(v == null ? "" : String(v));
}

function fmt_date(d) {
    return d ? frappe.datetime.str_to_user(d) : "";
}

function num(v) {
    const n = parseFloat(v);
    return isNaN(n) ? 0 : (Math.round(n * 100) / 100);
}

function initials(name) {
    return (name || "?").trim().split(/\s+/).slice(0, 2).map(w => w[0]).join("").toUpperCase();
}

function lh_inject_styles() {
    if (document.getElementById("lh-style")) return;
    const css = `
    .lh-modal .modal-body { padding: 0; background: var(--bg-color); }
    .lh-wrap { padding: 20px 24px 24px; max-height: 72vh; overflow-y: auto; }

    .lh-head { display: flex; align-items: center; gap: 16px; padding: 18px 20px;
        border-radius: 14px; color: #fff; margin-bottom: 18px;
        background: linear-gradient(135deg, #1e3a8a 0%, #2563eb 55%, #38bdf8 100%); }
    .lh-avatar { width: 56px; height: 56px; border-radius: 50%; flex: none;
        background: rgba(255,255,255,.2); border: 2px solid rgba(255,255,255,.55);
        display: flex; align-items: center; justify-content: center;
        font-size: 20px; font-weight: 700; letter-spacing: .5px; }
    .lh-head h3 { margin: 0 0 2px; font-size: 18px; font-weight: 700; color: #fff; }
    .lh-head .lh-sub { font-size: 12.5px; opacity: .92; }
    .lh-chip { display: inline-block; margin: 6px 6px 0 0; padding: 2px 10px; font-size: 11px;
        border-radius: 999px; background: rgba(255,255,255,.18); }

    .lh-kpis { display: grid; grid-template-columns: repeat(5, 1fr); gap: 12px; margin-bottom: 22px; }
    .lh-kpi { background: var(--card-bg); border: 1px solid var(--border-color);
        border-radius: 12px; padding: 12px 14px; }
    .lh-kpi .v { font-size: 22px; font-weight: 700; line-height: 1.1; color: var(--text-color); }
    .lh-kpi .l { font-size: 11.5px; color: var(--text-muted); margin-top: 4px; }
    .lh-kpi.ok .v { color: var(--green-600, #16a34a); }
    .lh-kpi.warn .v { color: var(--orange-600, #ea580c); }
    .lh-kpi.bad .v { color: var(--red-600, #dc2626); }

    .lh-title { font-size: 13px; font-weight: 700; text-transform: uppercase; letter-spacing: .06em;
        color: var(--text-muted); margin: 0 0 10px; }

    .lh-bal-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(210px, 1fr));
        gap: 12px; margin-bottom: 24px; }
    .lh-bal { background: var(--card-bg); border: 1px solid var(--border-color);
        border-radius: 12px; padding: 14px; }
    .lh-bal .t { font-size: 12.5px; font-weight: 600; color: var(--text-color); min-height: 32px; }
    .lh-bal .big { font-size: 26px; font-weight: 700; color: var(--text-color); }
    .lh-bal .big small { font-size: 12px; font-weight: 500; color: var(--text-muted); }
    .lh-bar { height: 6px; border-radius: 99px; background: var(--control-bg); overflow: hidden; margin: 8px 0; }
    .lh-bar > span { display: block; height: 100%; border-radius: 99px; background: #2563eb; }
    .lh-bar.low > span { background: #f59e0b; }
    .lh-bar.none > span { background: #ef4444; }
    .lh-bal .m { font-size: 11.5px; color: var(--text-muted); }

    .lh-tabs { display: flex; gap: 6px; border-bottom: 1px solid var(--border-color); margin-bottom: 12px; }
    .lh-tab { padding: 8px 14px; font-size: 13px; font-weight: 600; cursor: pointer;
        color: var(--text-muted); border-bottom: 2px solid transparent; margin-bottom: -1px; }
    .lh-tab.active { color: #2563eb; border-bottom-color: #2563eb; }
    .lh-tab .c { margin-left: 6px; font-size: 11px; padding: 1px 7px; border-radius: 99px;
        background: var(--control-bg); color: var(--text-muted); }
    .lh-pane { display: none; } .lh-pane.active { display: block; }

    .lh-table-box { border: 1px solid var(--border-color); border-radius: 12px; overflow: auto;
        background: var(--card-bg); max-height: 340px; }
    .lh-table { width: 100%; border-collapse: collapse; font-size: 12.5px; }
    .lh-table th { position: sticky; top: 0; z-index: 1; background: var(--control-bg);
        text-align: left; padding: 10px 12px; font-size: 11.5px; font-weight: 700;
        color: var(--text-muted); text-transform: uppercase; letter-spacing: .04em; white-space: nowrap; }
    .lh-table td { padding: 10px 12px; border-top: 1px solid var(--border-color);
        color: var(--text-color); vertical-align: top; }
    .lh-table tbody tr:hover { background: var(--control-bg); }
    .lh-empty { text-align: center; padding: 28px; color: var(--text-muted); }

    .lh-pill { display: inline-block; padding: 2px 10px; border-radius: 999px; font-size: 11.5px;
        font-weight: 600; white-space: nowrap; }
    .lh-pill.Approved { background: #dcfce7; color: #166534; }
    .lh-pill.Open { background: #fef3c7; color: #92400e; }
    .lh-pill.Rejected { background: #fee2e2; color: #991b1b; }
    .lh-pill.Cancelled { background: #e5e7eb; color: #374151; }
    [data-theme="dark"] .lh-pill.Approved { background: #14532d; color: #bbf7d0; }
    [data-theme="dark"] .lh-pill.Open { background: #78350f; color: #fde68a; }
    [data-theme="dark"] .lh-pill.Rejected { background: #7f1d1d; color: #fecaca; }
    [data-theme="dark"] .lh-pill.Cancelled { background: #374151; color: #e5e7eb; }

    @media (max-width: 768px) { .lh-kpis { grid-template-columns: repeat(2, 1fr); } }
    `;
    $("<style id='lh-style'>").text(css).appendTo("head");
}

function lh_table(headers, rows, emptyText) {
    if (!rows.length) return `<div class="lh-table-box"><div class="lh-empty">${esc(emptyText)}</div></div>`;
    return `<div class="lh-table-box"><table class="lh-table">
        <thead><tr>${headers.map(h => `<th>${esc(h)}</th>`).join("")}</tr></thead>
        <tbody>${rows.join("")}</tbody></table></div>`;
}

/* ---------- popup ---------- */

function show_leave_history(employee) {
    lh_inject_styles();

    frappe.call({
        method: "orion_erp.orion_erp.report.leave_history.leave_history.get_employee_leave_history",
        args: { employee: employee },
        freeze: true,
        callback: function (r) {
            const d = r.message;
            if (!d) return;
            const e = d.employee;
            const apps = d.applications || [];

            const approved = apps.filter(a => a.status === "Approved" && a.docstatus === 1);
            const pending = apps.filter(a => a.status === "Open");
            const rejected = apps.filter(a => a.status === "Rejected");
            const daysTaken = approved.reduce((s, a) => s + num(a.total_leave_days), 0);

            const kpi = (v, l, cls) => `<div class="lh-kpi ${cls || ""}"><div class="v">${v}</div><div class="l">${l}</div></div>`;

            const balances = (d.balances || []).map(b => {
                const total = num(b.total), taken = num(b.taken), remaining = num(b.remaining);
                const pct = total > 0 ? Math.min(100, Math.round((taken / total) * 100)) : 0;
                const cls = remaining <= 0 ? "none" : (total > 0 && remaining / total <= 0.2 ? "low" : "");
                return `<div class="lh-bal">
                    <div class="t">${esc(b.leave_type)}</div>
                    <div class="big">${remaining} <small>/ ${total} ${__("available")}</small></div>
                    <div class="lh-bar ${cls}"><span style="width:${pct}%"></span></div>
                    <div class="m">${__("Taken")} ${taken} &middot; ${__("Pending")} ${num(b.pending)}</div>
                </div>`;
            }).join("") || `<div class="lh-empty">${__("No leave balance found")}</div>`;

            const appRows = apps.map(a => `<tr>
                <td><a href="/app/leave-application/${encodeURIComponent(a.name)}" target="_blank">${esc(a.name)}</a></td>
                <td>${esc(a.leave_type)}</td>
                <td>${fmt_date(a.from_date)}</td>
                <td>${fmt_date(a.to_date)}</td>
                <td><b>${num(a.total_leave_days)}</b>${a.half_day ? ` <span class="text-muted">(${__("Half day")})</span>` : ""}</td>
                <td><span class="lh-pill ${esc(a.status)}">${esc(a.status)}</span></td>
                <td>${fmt_date(a.posting_date)}</td>
                <td>${esc(a.leave_approver_name)}</td>
                <td>${esc(a.description)}</td></tr>`);

            const allocRows = (d.allocations || []).map(a => `<tr>
                <td>${esc(a.leave_type)}</td>
                <td>${fmt_date(a.from_date)}</td>
                <td>${fmt_date(a.to_date)}</td>
                <td>${num(a.new_leaves_allocated)}</td>
                <td>${num(a.carry_forwarded_leaves_count)}</td>
                <td><b>${num(a.total_leaves_allocated)}</b></td></tr>`);

            const html = `
            <div class="lh-wrap">
                <div class="lh-head">
                    <div class="lh-avatar">${esc(initials(e.employee_name))}</div>
                    <div>
                        <h3>${esc(e.employee_name)}</h3>
                        <div class="lh-sub">${esc(e.name)} &middot; ${esc(e.designation)}</div>
                        <div>
                            ${e.department ? `<span class="lh-chip">${esc(e.department)}</span>` : ""}
                            ${e.company ? `<span class="lh-chip">${esc(e.company)}</span>` : ""}
                            ${e.date_of_joining ? `<span class="lh-chip">${__("Joined")} ${fmt_date(e.date_of_joining)}</span>` : ""}
                            <span class="lh-chip">${esc(e.status)}</span>
                        </div>
                    </div>
                </div>

                <div class="lh-kpis">
                    ${kpi(apps.length, __("Total Applications"))}
                    ${kpi(approved.length, __("Approved"), "ok")}
                    ${kpi(pending.length, __("Pending"), "warn")}
                    ${kpi(rejected.length, __("Rejected"), "bad")}
                    ${kpi(num(daysTaken), __("Days Taken"))}
                </div>

                <div class="lh-title">${__("Leave Balance (as of today)")}</div>
                <div class="lh-bal-grid">${balances}</div>

                <div class="lh-tabs">
                    <div class="lh-tab active" data-pane="apps">${__("Applications")}<span class="c">${apps.length}</span></div>
                    <div class="lh-tab" data-pane="alloc">${__("Allocations")}<span class="c">${allocRows.length}</span></div>
                </div>
                <div class="lh-pane active" data-pane="apps">
                    ${lh_table([__("ID"), __("Leave Type"), __("From"), __("To"), __("Days"), __("Status"),
                                __("Applied On"), __("Approver"), __("Reason")], appRows, __("No leave applications"))}
                </div>
                <div class="lh-pane" data-pane="alloc">
                    ${lh_table([__("Leave Type"), __("From"), __("To"), __("New"), __("Carry Forward"), __("Total")],
                               allocRows, __("No allocations"))}
                </div>
            </div>`;

            const dialog = new frappe.ui.Dialog({
                title: __("Leave History"),
                size: "extra-large",
                fields: [{ fieldtype: "HTML", fieldname: "body", options: html }],
            });
            dialog.$wrapper.addClass("lh-modal");
            dialog.show();

            // Tab switching
            dialog.$wrapper.on("click", ".lh-tab", function () {
                const pane = $(this).attr("data-pane");
                dialog.$wrapper.find(".lh-tab").removeClass("active");
                dialog.$wrapper.find(".lh-pane").removeClass("active");
                $(this).addClass("active");
                dialog.$wrapper.find(`.lh-pane[data-pane="${pane}"]`).addClass("active");
            });
        },
    });
}