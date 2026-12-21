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

  -- 5. Nothing stuck that nobody can approve
  if exists(select 1 from bug_signals where sig = 'data|no-approver' and status = 'open') then fails := fails || ' requests-without-approver;'; end if;

  raise exception 'RESULT: %', case when fails = '' then 'ALL OK' else 'FAILED:' || fails end;
end $$;
