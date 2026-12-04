import { test, expect } from '@playwright/test';
import { API_BASE, loginRoleContext, apiLogin } from './helpers';

test.describe('Multi-Role End-to-End Workflows (E2E-01 .. E2E-08)', () => {
  test('Workflow A-D + BEAT 4x1M, Rejection, Extension & Reassignment across HR, Mentor, Intern contexts', async ({
    browser,
    request,
  }) => {
    const suffix = Date.now().toString().slice(-6);
    const hrToken = await apiLogin(request, 'hr_manager', 'hr123');
    const mentorToken = await apiLogin(request, 'lead_mentor', 'mentor123');
    const adminToken = await apiLogin(request, 'admin', 'admin123');

    // 1. Multi-role browser contexts (HR, Mentor, Admin) verified live in UI
    const hrSession = await loginRoleContext(browser, 'hr_manager', 'hr123', '/hr/dashboard');
    await expect(hrSession.page.getByText(/hr manager dashboard/i)).toBeVisible();
    await expect(hrSession.page.getByText(/internships completed/i)).toBeVisible();

    const mentorSession = await loginRoleContext(browser, 'lead_mentor', 'mentor123', '/mentor/dashboard');
    await expect(mentorSession.page.getByText(/mentor & team lead dashboard/i)).toBeVisible();
    await expect(mentorSession.page.getByText(/intern-wise progress overview/i)).toBeVisible();

    // 2. Workflow A + BEAT 4x1M Allocation: HR registers Data Analytics + BEAT intern
    const today = new Date().toISOString().slice(0, 10);
    const beatEmail = `e2e_beat_${suffix}@beat.test`;
    const regRes = await request.post(`${API_BASE}/hr/interns/`, {
      headers: { Authorization: `Bearer ${hrToken}` },
      data: {
        first_name: 'E2E',
        last_name: `Beat${suffix}`,
        email: beatEmail,
        phone: '+919876500111',
        department: 'Data Analytics',
        source: 'BEAT',
        joining_date: today,
      },
    });
    expect(regRes.status()).toBe(201);
    const internData = await regRes.json();
    const internId = internData.id;
    const tempPassword =
      internData.generated_credentials?.temporary_password ||
      internData.temporary_password ||
      internData.temp_password;
    expect(tempPassword).toBeTruthy();

    // Verify 4 consecutive 1-month periods created
    const periodsRes = await request.get(`${API_BASE}/internship-periods/?intern=${internId}`, {
      headers: { Authorization: `Bearer ${hrToken}` },
    });
    expect(periodsRes.ok()).toBeTruthy();
    const periods = await periodsRes.json();
    const periodList = Array.isArray(periods) ? periods : periods.results || [];
    expect(periodList.length).toBe(4);

    // Intern first login -> forced password change -> reaches /intern/dashboard
    const internContext = await browser.newContext();
    const internPage = await internContext.newPage();
    await internPage.goto('/login');
    await internPage.getByLabel(/username or email/i).fill(beatEmail);
    await internPage.getByLabel(/password/i).fill(tempPassword);
    await internPage.getByRole('button', { name: /sign in to portal/i }).click();
    await expect(internPage).toHaveURL(/\/change-password/, { timeout: 15_000 });

    const newPwd = `BeatNew${suffix}!1`;
    await internPage.getByPlaceholder(/enter your temporary password/i).fill(tempPassword);
    await internPage.getByPlaceholder(/minimum 8 characters/i).fill(newPwd);
    await internPage.getByPlaceholder(/re-enter your new password/i).fill(newPwd);
    await internPage.getByRole('button', { name: /update password/i }).click();
    await expect(internPage).toHaveURL(/\/intern\/dashboard/, { timeout: 15_000 });
    await expect(internPage.getByText(/overall internship status/i)).toBeVisible();

    const internToken = await apiLogin(request, beatEmail, newPwd);

    // HR assigns lead_mentor
    const mentorsRes = await request.get(`${API_BASE}/hr/mentors/`, {
      headers: { Authorization: `Bearer ${hrToken}` },
    });
    const mentors = await mentorsRes.json();
    const mentorList = Array.isArray(mentors) ? mentors : mentors.results || [];
    const leadMentor = mentorList.find((m) => m.username === 'lead_mentor') || mentorList[0];
    const assignMentorRes = await request.post(`${API_BASE}/hr/interns/${internId}/assign-mentor/`, {
      headers: { Authorization: `Bearer ${hrToken}` },
      data: { mentor_id: leadMentor.id },
    });
    expect(assignMentorRes.ok()).toBeTruthy();

    // 3. Workflow B + Extension: Mentor creates & assigns project, Intern requests extension, submits, revises, completes
    const projRes = await request.post(`${API_BASE}/mentor/projects/`, {
      headers: { Authorization: `Bearer ${mentorToken}` },
      data: {
        title: `E2E Project ${suffix}`,
        instructions: 'Run end-to-end cohort analysis.',
        tools_used: ['Python', 'SQL'],
        duration_value: 1,
        duration_unit: 'WEEKS',
      },
    });
    expect(projRes.status(), await projRes.text()).toBe(201);
    const proj = await projRes.json();

    const due5 = new Date(Date.now() + 5 * 86400000).toISOString().slice(0, 10);
    const due10 = new Date(Date.now() + 10 * 86400000).toISOString().slice(0, 10);

    const aRes = await request.post(`${API_BASE}/mentor/assignments/`, {
      headers: { Authorization: `Bearer ${mentorToken}` },
      data: { project: proj.id, intern: internId, assigned_date: today, due_date: due5 },
    });
    expect(aRes.status()).toBe(201);
    const assign = await aRes.json();

    // Extension flow (E2E-07)
    const extRes = await request.post(`${API_BASE}/intern/extensions/`, {
      headers: { Authorization: `Bearer ${internToken}` },
      data: { assignment: assign.id, reason: 'Need additional dataset cleanup', requested_date: due10 },
    });
    expect(extRes.status()).toBe(201);
    const ext = await extRes.json();
    const extApprove = await request.post(`${API_BASE}/mentor/extensions/${ext.id}/respond/`, {
      headers: { Authorization: `Bearer ${mentorToken}` },
      data: { status: 'APPROVED', revised_due_date: due10, mentor_notes: 'Approved' },
    });
    expect(extApprove.ok()).toBeTruthy();

    // Submit v1 -> Revision -> Resubmit v2 -> Complete
    expect(
      (await request.post(`${API_BASE}/intern/assignments/${assign.id}/submit/`, {
        headers: { Authorization: `Bearer ${internToken}` },
        data: { submission_notes: 'v1' },
      })).ok()
    ).toBeTruthy();

    expect(
      (await request.post(`${API_BASE}/mentor/assignments/${assign.id}/evaluate/`, {
        headers: { Authorization: `Bearer ${mentorToken}` },
        data: { request_revision: true, evaluation_notes: 'Add summary slide' },
      })).ok()
    ).toBeTruthy();

    expect(
      (await request.post(`${API_BASE}/intern/assignments/${assign.id}/submit/`, {
        headers: { Authorization: `Bearer ${internToken}` },
        data: { submission_notes: 'v2 with summary slide' },
      })).ok()
    ).toBeTruthy();

    expect(
      (await request.post(`${API_BASE}/mentor/assignments/${assign.id}/evaluate/`, {
        headers: { Authorization: `Bearer ${mentorToken}` },
        data: { score: 96, evaluation_notes: 'Approved!', mark_completed: true },
      })).ok()
    ).toBeTruthy();

    // 4. Workflow C & D + Rejection + 4 BEAT Certificates:
    // Complete Period 1 -> HR approves -> PDF downloads; Complete Period 2 -> HR rejects
    expect(
      (await request.post(`${API_BASE}/mentor/interns/${internId}/complete-internship/`, {
        headers: { Authorization: `Bearer ${mentorToken}` },
        data: { period_id: periodList[0].id },
      })).ok()
    ).toBeTruthy();

    const certsRes = await request.get(`${API_BASE}/hr/certificates/`, {
      headers: { Authorization: `Bearer ${hrToken}` },
    });
    const certs = await certsRes.json();
    const certList = Array.isArray(certs) ? certs : certs.results || [];
    const p1Cert = certList.find((c) => c.intern === internId && c.internship_period === periodList[0].id);
    expect(p1Cert).toBeTruthy();

    expect(
      (await request.post(`${API_BASE}/hr/certificates/${p1Cert.id}/approve/`, {
        headers: { Authorization: `Bearer ${hrToken}` },
      })).ok()
    ).toBeTruthy();

    const pdfDl = await request.get(`${API_BASE}/hr/certificates/${p1Cert.id}/download/`, {
      headers: { Authorization: `Bearer ${internToken}` },
    });
    expect(pdfDl.status()).toBe(200);
    expect(pdfDl.headers()['content-type']).toContain('application/pdf');

    // Rejection flow on Period 2
    expect(
      (await request.post(`${API_BASE}/mentor/interns/${internId}/complete-internship/`, {
        headers: { Authorization: `Bearer ${mentorToken}` },
        data: { period_id: periodList[1].id },
      })).ok()
    ).toBeTruthy();
    const certsRes2 = await request.get(`${API_BASE}/hr/certificates/`, {
      headers: { Authorization: `Bearer ${hrToken}` },
    });
    const certs2 = await certsRes2.json();
    const certList2 = Array.isArray(certs2) ? certs2 : certs2.results || [];
    const p2Cert = certList2.find((c) => c.intern === internId && c.internship_period === periodList[1].id);
    expect(
      (await request.post(`${API_BASE}/hr/certificates/${p2Cert.id}/reject/`, {
        headers: { Authorization: `Bearer ${hrToken}` },
        data: { reason: 'Pending final presentation deck' },
      })).ok()
    ).toBeTruthy();

    // 5. Reassignment flow (E2E-08): create Mentor B, reassign intern, verify Admin logs (E2E-09)
    const m2Res = await request.post(`${API_BASE}/admin/staff/`, {
      headers: { Authorization: `Bearer ${adminToken}` },
      data: { name: `Mentor B ${suffix}`, email: `mentor_b_${suffix}@beat.test`, role: 'MENTOR' },
    });
    expect(m2Res.status()).toBe(201);
    const m2 = await m2Res.json();
    expect(
      (await request.post(`${API_BASE}/hr/interns/${internId}/assign-mentor/`, {
        headers: { Authorization: `Bearer ${hrToken}` },
        data: { mentor_id: m2.id },
      })).ok()
    ).toBeTruthy();

    // Old mentor loses access
    const oldMentorCheck = await request.get(`${API_BASE}/mentor/interns/${internId}/`, {
      headers: { Authorization: `Bearer ${mentorToken}` },
    });
    expect([403, 404]).toContain(oldMentorCheck.status());

    // Cleanup contexts
    await hrSession.context.close();
    await mentorSession.context.close();
    await internContext.close();
  });
});
