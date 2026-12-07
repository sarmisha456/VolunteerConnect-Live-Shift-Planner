from datetime import date
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import transaction, IntegrityError
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from .models import Profile, Event, Shift, Signup, Attendance, Announcement, AuditLog
from .forms import RegisterForm, EventForm, ShiftForm, AnnouncementForm
from .decorators import roles_required

def audit_action(user, action, obj, details=""):
    AuditLog.objects.create(actor=user, action=action, object_type=obj.__class__.__name__,
                            object_id=obj.pk, details=details)

def register(request):
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        Profile.objects.create(user=user, role="VOLUNTEER")
        login(request, user)
        messages.success(request, "Welcome to VolunteerConnect!")
        return redirect("dashboard")
    return render(request, "core/register.html", {"form": form})

@login_required
def dashboard(request):
    role = getattr(getattr(request.user, "profile", None), "role", "ADMIN" if request.user.is_superuser else "VOLUNTEER")
    shifts_qs = Shift.objects.select_related("event").filter(ends_at__gte=timezone.now())
    if role == "VOLUNTEER":
        my_signups = Signup.objects.filter(volunteer=request.user, status="CONFIRMED").select_related("shift", "shift__event")
        shifts_qs = shifts_qs.exclude(signups__volunteer=request.user, signups__status="CONFIRMED")
    else:
        my_signups = Signup.objects.none()
    context = {
      "role": role, "event_count": Event.objects.count(), "shift_count": shifts_qs.count(),
      "volunteer_count": Signup.objects.filter(status="CONFIRMED").values("volunteer").distinct().count(),
      "my_signups": my_signups, "upcoming_shifts": shifts_qs[:8],
      "announcements": Announcement.objects.select_related("created_by")[:5],
      "recent_logs": AuditLog.objects.select_related("actor")[:6],
    }
    return render(request, "core/dashboard.html", context)

@login_required
def dashboard_api(request):
    shifts = Shift.objects.filter(ends_at__gte=timezone.now()).select_related("event").order_by("starts_at")[:20]
    data = [{"id": s.id, "title": s.title, "event": s.event.title, "zone": s.zone,
             "starts": timezone.localtime(s.starts_at).strftime("%d %b %Y, %I:%M %p"),
             "capacity": s.capacity, "filled": s.signups.filter(status="CONFIRMED").count(),
             "vacancies": s.vacancies} for s in shifts]
    return JsonResponse({"updated_at": timezone.localtime().strftime("%H:%M:%S"), "shifts": data})

@login_required
def events(request):
    return render(request, "core/events.html", {"events": Event.objects.all().order_by("-start_date")})
@login_required
@roles_required("ORGANIZER", "ZONE_LEAD", "ADMIN")
def event_create(request):
    form = EventForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        event = form.save(commit=False); event.created_by = request.user; event.save()
        audit_action(request.user, "Created event", event, event.title)
        messages.success(request, "Event created successfully."); return redirect("events")
    return render(request, "core/form.html", {"form": form, "heading": "Create an event"})

@login_required
def shifts(request):
    qs = Shift.objects.select_related("event").annotate(signup_total=Count("signups", filter=Q(signups__status="CONFIRMED")))
    return render(request, "core/shifts.html", {"shifts": qs})
@login_required
@roles_required("ORGANIZER", "ZONE_LEAD", "ADMIN")
def shift_create(request):
    form = ShiftForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        shift = form.save()
        audit_action(request.user, "Created shift", shift, shift.title)
        messages.success(request, "Shift created successfully."); return redirect("shifts")
    return render(request, "core/form.html", {"form": form, "heading": "Create a shift"})

@login_required
def signup(request, shift_id):
    if request.method != "POST": return redirect("shifts")
    if getattr(getattr(request.user, "profile", None), "role", "VOLUNTEER") != "VOLUNTEER" and not request.user.is_superuser:
        messages.error(request, "Only volunteer accounts can sign up."); return redirect("shifts")
    try:
        with transaction.atomic():
            shift = Shift.objects.select_for_update().get(pk=shift_id)
            if shift.ends_at <= timezone.now(): raise ValueError("This shift has already ended.")
            existing = Signup.objects.filter(shift=shift, volunteer=request.user).first()
            if existing and existing.status == "CONFIRMED": raise ValueError("You are already signed up.")
            overlap = Signup.objects.filter(volunteer=request.user, status="CONFIRMED",
                shift__starts_at__lt=shift.ends_at, shift__ends_at__gt=shift.starts_at).exclude(shift=shift).exists()
            if overlap: raise ValueError("This shift overlaps another confirmed shift in your schedule.")
            if Signup.objects.filter(shift=shift, status="CONFIRMED").count() >= shift.capacity:
                raise ValueError("Sorry, this shift is full.")
            if existing:
                existing.status = "CONFIRMED"; existing.save()
                signup_obj = existing
            else:
                signup_obj = Signup.objects.create(shift=shift, volunteer=request.user)
            audit_action(request.user, "Signed up", signup_obj, shift.title)
        messages.success(request, "Your shift signup is confirmed.")
    except (ValueError, IntegrityError) as exc:
        messages.error(request, str(exc) or "Signup could not be completed. Please retry.")
    return redirect("shifts")

@login_required
def withdraw(request, signup_id):
    item = get_object_or_404(Signup, pk=signup_id)
    role = getattr(getattr(request.user, "profile", None), "role", "VOLUNTEER")
    if item.volunteer_id != request.user.id and role not in ("ORGANIZER", "ZONE_LEAD", "ADMIN") and not request.user.is_superuser:
        messages.error(request, "You cannot withdraw another volunteer."); return redirect("dashboard")
    if request.method == "POST":
        with transaction.atomic():
            item = Signup.objects.select_for_update().get(pk=signup_id)
            item.status = "WITHDRAWN"; item.save()
            audit_action(request.user, "Withdrew signup", item, item.shift.title)
        messages.success(request, "Signup withdrawn; the vacancy is now available.")
    return redirect("dashboard")

@login_required
@roles_required("ORGANIZER", "ZONE_LEAD", "ADMIN")
def attendance(request, signup_id):
    item = get_object_or_404(Signup, pk=signup_id, status="CONFIRMED")
    if request.method == "POST":
        present = request.POST.get("present") == "yes"
        Attendance.objects.update_or_create(signup=item, defaults={"marked_by": request.user, "present": present})
        audit_action(request.user, "Marked attendance", item, f"Present={present}")
        messages.success(request, "Attendance saved.")
    return redirect("shifts")

@login_required
def announcements(request):
    return render(request, "core/announcements.html", {"announcements": Announcement.objects.select_related("event", "created_by")})
@login_required
@roles_required("ORGANIZER", "ZONE_LEAD", "ADMIN")
def announcement_create(request):
    form = AnnouncementForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        item = form.save(commit=False); item.created_by = request.user; item.save()
        audit_action(request.user, "Published announcement", item, item.title)
        messages.success(request, "Announcement published."); return redirect("announcements")
    return render(request, "core/form.html", {"form": form, "heading": "Publish announcement"})

@login_required
@roles_required("ORGANIZER", "ZONE_LEAD", "ADMIN")
def audit(request):
    return render(request, "core/audit.html", {"logs": AuditLog.objects.select_related("actor")[:150]})
