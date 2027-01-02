-- Server rules that real problems taught us. Run with the Supabase execute_sql tool before every release.
-- Everything runs inside one block that ends with an error, so NOTHING is saved.
-- Pass = the error message is exactly: RESULT: ALL OK
do $$
declare fails text := ''; ok boolean; v jsonb; u uuid; emp uuid; cand uuid; post uuid; dd date := current_date + 35; r text;
begin
  -- 1. Work plan (Anu, 21 Dec): each change touches only its own task
  select id, auth_uid into emp, u from employees where active and auth_uid is not null and coalesce(access,'') = '' limit 1;
  perform set_config('role', 'authenticated', true);
  perform set_config('request.jwt.claims', json_build_object('sub', u, 'role', 'authenticated')::text, true);
  perform public.plan_apply(dd, '[{"id":"a","from":"10:00","task":"A"}]');
  perform public.plan_apply(dd, '[{"id":"b","from":"09:00","task":"B"}]');            -- a second device that never saw A
  perform public.plan_apply(dd, '[]', '[{"id":"a","from":"10:00","task":"A","st":"done"}]');
  v := public.plan_apply(dd, '[{"id":"c","from":"11:00","task":"C"}]', '[]', array['b']);
  if (select string_agg(e->>'id', ',' order by e->>'from') from jsonb_array_elements(v) e) <> 'a,c' then fails := fails || ' plan_apply;'; end if;
  if (select e->>'st' from jsonb_array_elements(v) e where e->>'id' = 'a') is distinct from 'done' then fails := fails || ' plan_apply-status;'; end if;

  perform set_config('role', 'postgres', true);   -- the remaining checks look at all data

  -- 2. Offers (Ganga, 21 Dec): a second request for an approved / waiting candidate is refused
  select candidate_id into cand from offer_approvals where candidate_id is not null and (status = 'pending' or (status = 'approved' and used_at is null)) limit 1;
  if cand is not null then
    ok := false; begin insert into offer_approvals(candidate_id, name, status) values (cand, 'rule test', 'pending'); exception when others then ok := true; end;
    if not ok then fails := fails || ' offer-duplicate;'; end if;
  end if;

  -- 3. Posters (21 Dec): no approval without a photo
  select c.id into post from celeb_posts c join employees e on e.id = c.employee_id where e.photo_at is null and c.status <> 'approved' limit 1;
  if post is not null then
    ok := false; begin update celeb_posts set status = 'approved' where id = post; exception when others then ok := true; end;
    if not ok then fails := fails || ' poster-photo;'; end if;
  end if;

  -- 4. HR's own requests (Sanjana, 21 Dec): the only HR of a company is approved finally by their manager
  for emp in select id from employees e where e.active and public.sole_hr(e.id) and e.reports_to is not null loop
    if coalesce(cardinality(public.approval_chain(emp)), 0) = 0 then fails := fails || ' sole-hr-no-manager;'; end if;
  end loop;

  -- 4b. Refreshing approvers (after a settings change) keeps HR's own requests with their manager (Sanjana, 21 Dec)
  perform public.refresh_pending_chains();
  if exists(select 1 from punch_fixes f where f.status = 'pending' and coalesce(cardinality(f.chain),0) = 0 and public.sole_hr(f.employee_id)) then fails := fails || ' refresh-chains-sole-hr;'; end if;

  -- 6. Cancel approved leave (22 Dec): staff only before it starts; manager needs a reason; the other side is told
  declare le employees; lm employees; l1 uuid; l2 uuid; st1 text; st2 text; ok1 boolean := false; ok2 boolean := false; begin
    select * into le from employees where name = 'Anu T C'; select * into lm from employees where id = le.reports_to;
    insert into leave_requests(employee_id, type, from_date, to_date, days, status, reason, decided_by, decided_at, chain, step)
      values (le.id, 'CL', current_date + 5, current_date + 5, 1, 'approved', 'rule test', lm.id, now(), array[lm.id], 1) returning id into l1;
    insert into leave_requests(employee_id, type, from_date, to_date, days, status, reason, decided_by, decided_at, chain, step)
      values (le.id, 'CL', current_date - 2, current_date - 2, 1, 'approved', 'rule test', lm.id, now(), array[lm.id], 1) returning id into l2;
    perform set_config('request.jwt.claims', json_build_object('sub', le.auth_uid, 'role', 'authenticated')::text, true);
    perform public.cancel_leave(l1, null); select status into st1 from leave_requests where id = l1;
    begin perform public.cancel_leave(l2, null); exception when others then ok1 := true; end;
    perform set_config('request.jwt.claims', json_build_object('sub', lm.auth_uid, 'role', 'authenticated')::text, true);
    begin perform public.cancel_leave(l2, ''); exception when others then ok2 := true; end;
    perform public.cancel_leave(l2, 'Came to office'); select status into st2 from leave_requests where id = l2;
    if st1 <> 'cancelled' or not ok1 or not ok2 or st2 <> 'cancelled' then fails := fails || ' leave-cancel-rules;'; end if;
    if not exists(select 1 from notifications where tag = 'lvc' || l1 and employee_id = lm.id) or not exists(select 1 from notifications where tag = 'lvc' || l2 and employee_id = le.id) then fails := fails || ' leave-cancel-notify;'; end if;
    perform set_config('request.jwt.claims', '', true);
  end;

  -- 6b. Came to work on a leave day (24 Dec, Peter): today's leave — staff can cancel only after checking in today
  declare ce employees; cm employees; t1 uuid; ok3 boolean := false; st3 text; td date := (now() at time zone 'Asia/Kolkata')::date; begin
    -- pick someone with no check-in today (no deletes: the automatic release job cannot approve a delete)
    select * into ce from employees e where e.active and e.auth_uid is not null and e.reports_to is not null and coalesce(e.access,'') <> 'dev'
      and not exists (select 1 from attendance a where a.employee_id = e.id and a.day = td) order by e.code limit 1;
    select * into cm from employees where id = ce.reports_to;
    insert into leave_requests(employee_id, type, from_date, to_date, days, status, reason, decided_by, decided_at, chain, step)
      values (ce.id, 'CL', td, td, 1, 'approved', 'rule test', cm.id, now(), array[cm.id], 1) returning id into t1;
    perform set_config('request.jwt.claims', json_build_object('sub', ce.auth_uid, 'role', 'authenticated')::text, true);
    begin perform public.cancel_leave(t1, null); exception when others then ok3 := true; end;
    insert into attendance(employee_id, day, in_at) values (ce.id, td, now());
    perform public.cancel_leave(t1, null); select status into st3 from leave_requests where id = t1;
    if not ok3 or st3 <> 'cancelled' then fails := fails || ' came-in-cancel;'; end if;
    if not exists(select 1 from notifications where tag = 'lvc' || t1 and employee_id = cm.id) then fails := fails || ' came-in-notify;'; end if;
    perform set_config('request.jwt.claims', '', true);
  end;

  -- 6c. Personal outing (28 Dec): needs manager approval, one start per approval, outside the 1 h break
  declare oe employees; otok text; otd date := (now() at time zone 'Asia/Kolkata')::date; oe1 text := ''; oe2 text := ''; on1 int; begin
    select e.* into oe from employees e where e.active and e.auth_uid is not null and coalesce(e.access,'') <> 'dev'
      and not exists (select 1 from attendance a where a.employee_id = e.id and a.day = otd)
      and not exists (select 1 from extra_breaks x where x.employee_id = e.id and x.kind = 'out' and date_trunc('month', x.day) = date_trunc('month', otd)) order by e.code desc limit 1;
    select token into otok from devices where active and kind = 'kiosk' limit 1;
    insert into attendance(employee_id, day, in_at) values (oe.id, otd, now() - interval '2 hours');
    perform set_config('request.jwt.claims', json_build_object('sub', oe.auth_uid, 'role', 'authenticated')::text, true);
    begin perform public.break_start(otok, 'out', now() - interval '1 minute'); exception when others then oe1 := sqlerrm; end;
    if oe1 not ilike '%approval%' then fails := fails || ' outing-without-approval;'; end if;
    insert into extra_breaks(employee_id, day, kind, minutes_req, minutes_ok, reason, status) values (oe.id, otd, 'out', 30, 30, 'rule test', 'approved');
    perform public.break_start(otok, 'out', now() - interval '1 minute');
    select count(*) into on1 from breaks where employee_id = oe.id and day = otd and kind = 'out'; if on1 <> 1 then fails := fails || ' outing-start;'; end if;
    update breaks set end_at = now() where employee_id = oe.id and day = otd and kind = 'out';
    begin perform public.break_start(otok, 'out', now()); exception when others then oe2 := sqlerrm; end;
    if oe2 not ilike '%approval%' then fails := fails || ' outing-reuse;'; end if;
    -- 2 hours a month in total (30 already approved): another 90 on a different day is fine, then 15 more is refused
    oe1 := ''; begin insert into extra_breaks(employee_id, day, kind, minutes_req, reason, status) values (oe.id, case when extract(day from otd) = 1 then otd + 1 else otd - 1 end, 'out', 90, 'rule test', 'pending'); exception when others then oe1 := sqlerrm; end;
    if oe1 <> '' then fails := fails || ' outing-month-split;'; end if;
    oe1 := ''; begin insert into extra_breaks(employee_id, day, kind, minutes_req, reason, status) values (oe.id, otd, 'out', 15, 'rule test', 'pending'); exception when others then oe1 := sqlerrm; end;
    if oe1 not ilike '%2 hours a month%' then fails := fails || ' outing-2h-month;'; end if;
    perform set_config('request.jwt.claims', '', true);
  end;

  -- 6d. HR marks an outing (28 Dec): only HR, no overlaps, employee told; task weight: only the giver changes it, points x weight
  declare hr employees; oe employees; otd date := (now() at time zone 'Asia/Kolkata')::date; e1 text := ''; e2 text := ''; n int; t1 uuid; giver employees; p1 int; p2 int; r jsonb; begin
    select * into hr from employees where active and access = 'hr' and auth_uid is not null and coalesce(company,'Aeden Fruits') = 'Aeden Fruits' limit 1;
    select e.* into oe from employees e where e.active and e.auth_uid is not null and coalesce(e.access,'') = '' and coalesce(e.company,'Aeden Fruits') = 'Aeden Fruits' and e.id <> hr.id
      and not exists (select 1 from attendance a where a.employee_id = e.id and a.day = otd) order by e.code limit 1;
    insert into attendance(employee_id, day, in_at) values (oe.id, otd, now() - interval '3 hours');
    perform set_config('request.jwt.claims', json_build_object('sub', oe.auth_uid, 'role', 'authenticated')::text, true);
    e1 := ''; begin perform public.task_leaderboard(null, null); exception when others then e1 := sqlerrm; end;
    if e1 not ilike '%private%' then fails := fails || ' task-lb-private;'; end if;
    e1 := '';
    begin perform public.hr_mark_outing(hr.id, otd, ((now() - interval '2 hours') at time zone 'Asia/Kolkata')::time, ((now() - interval '90 minutes') at time zone 'Asia/Kolkata')::time, 'x'); exception when others then e1 := sqlerrm; end;
    if e1 not ilike '%Only HR%' then fails := fails || ' hrout-staff-blocked;'; end if;
    perform set_config('request.jwt.claims', json_build_object('sub', hr.auth_uid, 'role', 'authenticated')::text, true);
    perform public.hr_mark_outing(oe.id, otd, ((now() - interval '2 hours') at time zone 'Asia/Kolkata')::time, ((now() - interval '90 minutes') at time zone 'Asia/Kolkata')::time, 'bank');
    select count(*) into n from breaks where employee_id = oe.id and day = otd and kind = 'out' and end_at is not null; if n <> 1 then fails := fails || ' hrout-break;'; end if;
    if not exists (select 1 from notifications where employee_id = oe.id and title like '%outing recorded%') then fails := fails || ' hrout-notify;'; end if;
    begin perform public.hr_mark_outing(oe.id, otd, ((now() - interval '110 minutes') at time zone 'Asia/Kolkata')::time, ((now() - interval '100 minutes') at time zone 'Asia/Kolkata')::time, 'x'); exception when others then e2 := sqlerrm; end;
    if e2 not ilike '%overlap%' then fails := fails || ' hrout-overlap;'; end if;
    -- a 'still out' outing: a second mark is refused with a clear message, and HR can close it with Mark back
    e2 := ''; begin perform public.hr_mark_outing(oe.id, otd, ((now() - interval '60 minutes') at time zone 'Asia/Kolkata')::time, null, 'x'); exception when others then e2 := sqlerrm; end;
    if e2 <> '' then fails := fails || ' hrout-still-out(' || e2 || ');'; end if;
    e2 := ''; begin perform public.hr_mark_outing(oe.id, otd, ((now() - interval '20 minutes') at time zone 'Asia/Kolkata')::time, ((now() - interval '10 minutes') at time zone 'Asia/Kolkata')::time, 'x'); exception when others then e2 := sqlerrm; end;
    if e2 not ilike '%Mark back%' then fails := fails || ' hrout-running-msg;'; end if;
    perform public.hr_end_outing(oe.id, otd, ((now() - interval '30 minutes') at time zone 'Asia/Kolkata')::time);
    if exists (select 1 from breaks where employee_id = oe.id and day = otd and kind = 'out' and end_at is null) then fails := fails || ' hrout-mark-back;'; end if;
    -- weight test on someone the leaderboard ranks (Accounts)
    select e.* into oe from employees e where e.active and e.auth_uid is not null and coalesce(e.access,'') = ''
      and coalesce((select data->'taskLb'->'depts' from app_settings where id = 1), '[]'::jsonb) ? coalesce(e.dept, '') order by e.code limit 1;
    select * into giver from employees where id = coalesce(oe.reports_to, hr.id);
    insert into tasks(title, assigned_to, assigned_by, status, done_at, due, first_due, weight) values ('rule test', oe.id, giver.id, 'done', now(), otd + 1, otd + 1, 1) returning id into t1;
    perform set_config('request.jwt.claims', json_build_object('sub', (select auth_uid from employees where access = 'dev' and auth_uid is not null limit 1), 'role', 'authenticated')::text, true);
    r := public.task_leaderboard(null, null); select (x->>'pts')::int into p1 from jsonb_array_elements(r->'top') x where x->>'id' = oe.id::text;
    perform set_config('request.jwt.claims', json_build_object('sub', oe.auth_uid, 'role', 'authenticated')::text, true);
    e2 := ''; begin update tasks set weight = 5 where id = t1; exception when others then e2 := sqlerrm; end;
    if e2 not ilike '%Only the person who gave%' then fails := fails || ' weight-guard;'; end if;
    perform set_config('request.jwt.claims', json_build_object('sub', hr.auth_uid, 'role', 'authenticated')::text, true);
    update tasks set weight = 5 where id = t1;
    perform set_config('request.jwt.claims', json_build_object('sub', (select auth_uid from employees where access = 'dev' and auth_uid is not null limit 1), 'role', 'authenticated')::text, true);
    r := public.task_leaderboard(null, null); select (x->>'pts')::int into p2 from jsonb_array_elements(r->'top') x where x->>'id' = oe.id::text;
    if coalesce(p2 - p1, 0) <> 20 then fails := fails || ' weight-points;'; end if;
    perform set_config('request.jwt.claims', '', true);
  end;

  -- 6e. Early leave (29 Dec): the check-out lock + 'Ask manager to leave early' must be switched on (it was hidden by checkoutRuleFrom = 2099)
  if coalesce((select (data->>'checkoutRuleFrom')::date from app_settings where id = 1), date '2026-12-02') > (now() at time zone 'Asia/Kolkata')::date then fails := fails || ' checkout-lock-hidden;'; end if;

  -- 6f. New employee codes (29 Dec): an old code points to the new one for 30 days only; unknown codes give nothing; new staff get ADN codes
  declare ce employees; begin
    select * into ce from employees where active and coalesce(access,'') <> 'dev' and coalesce(company,'Aeden Fruits') = 'Aeden Fruits' order by code limit 1;
    insert into employee_code_history(employee_id, old_code, new_code, changed_at) values (ce.id, 'ZZT901', ce.code, now() - interval '1 day'), (ce.id, 'ZZT902', ce.code, now() - interval '31 days');
    if public.code_moved('zzt901') is distinct from ce.code then fails := fails || ' code-moved;'; end if;
    if public.code_moved('ZZT902') is not null or public.code_moved('NOPE000') is not null then fails := fails || ' code-moved-expiry;'; end if;
    if position('ADN-CODES' in pg_get_functiondef('public.intern_convert'::regproc)) = 0 then fails := fails || ' intern-convert-adn;'; end if;
  end;

  -- 6g. Office internet address (29 Dec, Ann John re-registering): 3 colleagues on computers from one address today = office; 2, or phones, are not enough
  declare a uuid; b uuid; c uuid; td date := (now() at time zone 'Asia/Kolkata')::date; begin
    select id into a from employees where active order by code limit 1; select id into b from employees where active order by code offset 1 limit 1; select id into c from employees where active order by code offset 2 limit 1;
    insert into seen_ips(ip, employee_id, day, kind) values ('10.99.99.1', a, td, 'pc'), ('10.99.99.1', b, td, 'pc'), ('10.99.99.1', c, td, 'mobile');
    if public.office_ip_known('10.99.99.1') then fails := fails || ' office-ip-too-easy;'; end if;
    insert into seen_ips(ip, employee_id, day, kind) values ('10.99.99.1', c, td, 'pc');
    if not public.office_ip_known('10.99.99.1') then fails := fails || ' office-ip-pc-3;'; end if;
  end;

  /* 6h T-0310 (1 Jan 2027): 3-hour early leave + extra break limit, PL rules, management final approval, regularise keeps ORBIS times; Warehouse / Anas exempt */
  declare e employees; m employees; hr employees; wh employees; kam uuid := 'cb08b70e-a6d6-449d-89d8-36bef392beaf';
  td date := (now() at time zone 'Asia/Kolkata')::date; x1 uuid; x2 uuid; err text; mon date; l1 uuid; st text; mw boolean; a1 timestamptz; s1 timestamptz;
  begin
  select * into e from employees x where x.active and x.auth_uid is not null and coalesce(x.access,'') = '' and coalesce(x.company,'Aeden Fruits') = 'Aeden Fruits'
    and not public.rule_exempt(x.id) and x.reports_to is not null and x.id <> kam
    and not exists (select 1 from attendance a where a.employee_id = x.id and a.day = td) order by x.code limit 1;
  select * into m from employees where id = e.reports_to;
  select * into hr from employees where active and access = 'hr' and auth_uid is not null and coalesce(company,'Aeden Fruits') = 'Aeden Fruits' and id <> e.id limit 1;
  select * into wh from employees x where x.active and x.dept = 'Warehouse' and x.auth_uid is not null and coalesce(x.access,'') = '' and x.reports_to is not null order by x.code limit 1;
  /* exemptions */
  if not public.rule_exempt(wh.id) or not public.rule_exempt('f06669db-04d0-4c6f-b866-4968bcb87835') or public.rule_exempt(e.id) then fails := fails || ' exempt;'; end if;
  /* 3-hour limit: extra break */
  insert into attendance(employee_id, day, in_at) values (e.id, td, now() - interval '3 hours');
  insert into extra_breaks(employee_id, day, kind, minutes_req, minutes_ok, reason, status) values (e.id, td, 'extra', 170, 170, 't0310 test', 'approved');
  if public.ee_used(e.id, td) <> 170 then fails := fails || ' ee_used=' || public.ee_used(e.id, td) || ';'; end if;
  insert into extra_breaks(employee_id, day, kind, minutes_req, reason, status) values (e.id, td, 'extra', 20, 't0310 test', 'pending') returning id into x1;
  perform set_config('request.jwt.claims', json_build_object('sub', m.auth_uid, 'role', 'authenticated')::text, true);
  err := ''; begin perform public.decide_extra(x1, 'approved', null); exception when others then err := sqlerrm; end;
  /* 1 Jan 2027 (hospital case): the manager CAN approve over the limit; HR is told and salary cuts the time over 3 h */
  if err <> '' or not exists (select 1 from notifications where tag = 'eecap' || x1) then fails := fails || ' over-cap-extra(' || left(err,60) || ');'; end if;
  /* 3-hour limit: early leave counts too */
  insert into early_outs(employee_id, day, leave_at, reason, status) values (e.id, td, '17:30', 't0310 test', 'pending') returning id into x2;
  err := ''; begin perform public.decide_early2(x2, 'approved', null, null); exception when others then err := sqlerrm; end;
  if err <> '' or not exists (select 1 from notifications where tag = 'eecap' || x2) then fails := fails || ' over-cap-early(' || left(err,60) || ');'; end if;
  perform set_config('request.jwt.claims', json_build_object('sub', hr.auth_uid, 'role', 'authenticated')::text, true);
  /* owner 1 Jan 2027: early leave before 4 PM is a half-day leave (not in the 3 h); after 4 PM it counts */
  if public.early_min(e.id, td, '13:00') <> 0 or public.early_min(e.id, td, '17:00') <= 0 then fails := fails || ' early-4pm;'; end if;
  /* exempt (warehouse): no limit */
  insert into extra_breaks(employee_id, day, kind, minutes_req, minutes_ok, reason, status) values (wh.id, td, 'extra', 170, 170, 't0310 test', 'approved');
  insert into extra_breaks(employee_id, day, kind, minutes_req, reason, status) values (wh.id, td, 'extra', 20, 't0310 test', 'pending') returning id into x1;
  perform set_config('request.jwt.claims', json_build_object('sub', (select auth_uid from employees where id = wh.reports_to), 'role', 'authenticated')::text, true);
  err := ''; begin perform public.decide_extra(x1, 'approved', null); exception when others then err := sqlerrm; end;
  if err ilike '%Monthly limit%' then fails := fails || ' exempt-cap;'; end if;
  /* earned leave rules (applied by the person) */
  mon := td + 21 + ((8 - extract(isodow from td + 21)::int) % 7);   -- a Monday at least 3 weeks away
  perform set_config('request.jwt.claims', json_build_object('sub', e.auth_uid, 'role', 'authenticated')::text, true);
  err := ''; begin insert into leave_requests(employee_id, type, from_date, to_date, days, reason) values (e.id, 'EL', td + 5, td + 5, 1, 't0310 test'); exception when others then err := sqlerrm; end;
  if err not ilike '%at least 14 days%' then fails := fails || ' el-notice(' || left(err,60) || ');'; end if;
  err := ''; begin insert into leave_requests(employee_id, type, from_date, to_date, days, reason) values (e.id, 'EL', mon, mon + 8, 7, 't0310 test'); exception when others then err := sqlerrm; end;
  if err not ilike '%at most 6 days%' then fails := fails || ' el-6days(' || left(err,60) || ');'; end if;
  insert into leave_requests(employee_id, type, from_date, to_date, days, reason) values (e.id, 'EL', mon, mon + 3, 4, 't0310 test') returning id into l1;
  err := ''; begin insert into leave_requests(employee_id, type, from_date, to_date, days, reason) values (e.id, 'EL', mon + 4, mon + 8, 3, 't0310 test'); exception when others then err := sqlerrm; end;
  if err not ilike '%at most 6 days%' then fails := fails || ' el-stretch(' || left(err,60) || ');'; end if;
  err := ''; begin insert into leave_requests(employee_id, type, from_date, to_date, days, reason) values (e.id, 'CL', mon + 4, mon + 4, 1, 't0310 test'); exception when others then err := sqlerrm; end;
  if err not ilike '%cannot be joined with earned leave%' then fails := fails || ' club-cl(' || left(err,60) || ');'; end if;
  /* earned leave: HR approval -> waits for management -> Kamarudden final */
  perform set_config('request.jwt.claims', json_build_object('sub', hr.auth_uid, 'role', 'authenticated')::text, true);
  perform public.decide_leave(l1, 'approved', null);
  select status, mgmt_wait into st, mw from leave_requests where id = l1;
  if st <> 'pending' or not mw then fails := fails || ' mgmt-wait(' || st || ',' || mw || ');'; end if;
  if not exists (select 1 from notifications where tag = 'plmg' || l1 and employee_id = kam) then fails := fails || ' mgmt-notify;'; end if;
  err := ''; begin perform public.decide_leave(l1, 'approved', null); exception when others then err := sqlerrm; end;
  if err not ilike '%Waiting for%management%' then fails := fails || ' mgmt-hr-blocked(' || left(err,60) || ');'; end if;
  perform set_config('request.jwt.claims', json_build_object('sub', (select auth_uid from employees where id = kam), 'role', 'authenticated')::text, true);
  perform public.decide_leave(l1, 'approved', null);
  select status into st from leave_requests where id = l1; if st <> 'approved' then fails := fails || ' mgmt-final(' || st || ');'; end if;
  /* final approver left while a leave waits: HR can then decide it (1 Jan 2027) */
  perform set_config('request.jwt.claims', json_build_object('sub', e.auth_uid, 'role', 'authenticated')::text, true);
  insert into leave_requests(employee_id, type, from_date, to_date, days, reason) values (e.id, 'EL', mon + 21, mon + 22, 2, 't0310 test') returning id into l1;
  perform set_config('request.jwt.claims', json_build_object('sub', hr.auth_uid, 'role', 'authenticated')::text, true);
  perform public.decide_leave(l1, 'approved', null);
  update app_settings set data = jsonb_set(data, '{plRule,final}', to_jsonb((select id::text from employees where not active order by code limit 1))) where id = 1;   -- final approver set to someone who has left
  err := ''; begin perform public.decide_leave(l1, 'approved', null); exception when others then err := sqlerrm; end;
  select status into st from leave_requests where id = l1; if st <> 'approved' then fails := fails || ' final-left(' || coalesce(st,'') || ' ' || left(err,50) || ');'; end if;
  update app_settings set data = jsonb_set(data, '{plRule,final}', to_jsonb(kam::text)) where id = 1;
  /* regularise: ORBIS's own times are kept on the request */
  perform set_config('request.jwt.claims', json_build_object('sub', e.auth_uid, 'role', 'authenticated')::text, true);
  insert into punch_fixes(employee_id, day, in_time, out_time, reason) values (e.id, td, '09:00', '18:00', 't0310 test') returning sys_in into s1;
  select in_at into a1 from attendance where employee_id = e.id and day = td;
  if s1 is distinct from a1 then fails := fails || ' fix-sys;'; end if;
  perform set_config('request.jwt.claims', '', true);
  end;
  -- 6i. Anniversary posters (1 Jan 2027, owner): no work-anniversary poster for the directors in celebSkipAnn; others still get one
  declare n int; o int; td date := (now() at time zone 'Asia/Kolkata')::date; begin
    perform set_config('request.jwt.claims', '{}', true);
    update celeb_posts set day = day - 3650 where day between td and td + 3 and kind = 'ann';
    perform public.celeb_prep();
    select count(*) into n from celeb_posts p where p.day between td and td + 3 and p.kind = 'ann' and coalesce((select data->'celebSkipAnn' from app_settings where id = 1), '[]'::jsonb) ? p.employee_id::text;
    if n > 0 or jsonb_array_length(coalesce((select data->'celebSkipAnn' from app_settings where id = 1), '[]'::jsonb)) < 3 then fails := fails || ' celeb-skip-ann;'; end if;
  end;
  -- 6j. Short Saturdays (owner 2 Jan 2027): 1st and 3rd Saturday the 9:00 shift ends 5 PM and the 9:30 shift 5:30 PM
  if public.sat_end('2027-01-02', null, '18:00') <> '17:00' or public.sat_end('2027-01-16', 's0930', '18:30') <> '17:30'
     or public.sat_end('2027-01-09', null, '18:00') <> '18:00' or public.sat_end('2027-01-04', null, '18:00') <> '18:00' or public.sat_end('2027-01-02', 'mum', '17:30') <> '17:30' then fails := fails || ' sat-early;'; end if;
  -- 5. Nothing stuck that nobody can approve
  if exists(select 1 from bug_signals where sig = 'data|no-approver' and status = 'open') then fails := fails || ' requests-without-approver;'; end if;

  raise exception 'RESULT: %', case when fails = '' then 'ALL OK' else 'FAILED:' || fails end;
end $$;
