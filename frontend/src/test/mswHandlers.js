import { http, HttpResponse } from 'msw';
import { setupServer } from 'msw/node';

let punchedIn = false;

export function resetMockAttendance(state = false) {
  punchedIn = state;
}

export const handlers = [
  http.get('*/api/public/website-config/', () =>
    HttpResponse.json({
      branding: {
        site_name: 'Beat Internship Portal',
        primary_logo: '/beat-logo.png',
        favicon: '/beat-logo.png',
      },
      theme: {
        theme_name: 'Beat Brand Indigo',
        primary_color: '#4C3D9F',
        secondary_color: '#3B2E82',
        background_color: '#F6F5FC',
      },
    })
  ),

  http.post('*/api/auth/login/', async ({ request }) => {
    const body = await request.json();
    if (body.username === 'hr_manager' && body.password === 'hr123') {
      return HttpResponse.json({
        access: 'mock-access-token',
        refresh: 'mock-refresh-token',
        user: {
          id: 2,
          username: 'hr_manager',
          email: 'hr@portal.example.com',
          full_name: 'Sarah Connor',
          role: 'HR',
          must_change_password: false,
        },
        must_change_password: false,
      });
    }
    return HttpResponse.json(
      { detail: 'Invalid username or password. Please try again.' },
      { status: 401 }
    );
  }),

  http.get('*/api/attendance/today/', () =>
    HttpResponse.json({
      attendance_enabled_for_role: true,
      allow_multiple_sessions_per_day: true,
      is_punched_in: punchedIn,
      has_completed_today: false,
      today_total_hours: punchedIn ? 0.5 : 2.5,
      active_session: punchedIn
        ? { id: 101, punch_in_time: new Date(Date.now() - 60000).toISOString() }
        : null,
    })
  ),

  http.post('*/api/attendance/punch-in/', () => {
    punchedIn = true;
    return HttpResponse.json(
      { id: 101, punch_in_time: new Date().toISOString(), status: 'PRESENT' },
      { status: 201 }
    );
  }),

  http.post('*/api/attendance/punch-out/', () => {
    punchedIn = false;
    return HttpResponse.json({
      id: 101,
      punch_out_time: new Date().toISOString(),
      total_hours: 3.0,
    });
  }),
];

export const server = setupServer(...handlers);
