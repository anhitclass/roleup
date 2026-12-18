"""Admin API ki common cheezein: staff permission, pagination, search/filter/sort, audit log."""
from django.db.models import F, Q
from rest_framework import mixins, permissions, viewsets
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response

from .models import AdminAction


class IsStaff(permissions.BasePermission):
    """Sirf staff (is_staff) users. Account active hona chahiye."""

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.is_active and user.is_staff)


class IsSuperuser(permissions.BasePermission):
    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.is_active and user.is_superuser)


class AdminPagination(PageNumberPagination):
    page_size = 25
    page_size_query_param = "page_size"
    max_page_size = 200

    def get_paginated_response(self, data):
        return Response(
            {
                "count": self.page.paginator.count,
                "page": self.page.number,
                "pages": self.page.paginator.num_pages,
                "results": data,
            }
        )


def truthy(value: str):
    lowered = str(value).strip().lower()
    if lowered in {"true", "1", "yes"}:
        return True
    if lowered in {"false", "0", "no"}:
        return False
    return value


class AdminViewSet(viewsets.GenericViewSet):
    """
    Base: koi action apne aap nahi. Har viewset jo chahiye wahi mixins jodta hai
    (AdminModelViewSet = poora create/read/update/delete).

    ?search=  : search_fields me icontains
    ?<param>= : filter_fields = {"param": "orm__lookup"}
    ?ordering=: ordering_fields me se (aage "-" se ulta)
    """

    permission_classes = [IsStaff]
    pagination_class = AdminPagination
    search_fields: tuple = ()
    filter_fields: dict = {}
    ordering_fields: tuple = ()
    default_ordering: tuple = ("-id",)
    audit_type = ""

    def filter_queryset(self, queryset):
        params = self.request.query_params
        term = params.get("search", "").strip()
        if term and self.search_fields:
            condition = Q()
            for field in self.search_fields:
                condition |= Q(**{f"{field}__icontains": term})
            queryset = queryset.filter(condition)
        for param, lookup in self.filter_fields.items():
            value = params.get(param)
            if value not in (None, ""):
                queryset = queryset.filter(**{lookup: truthy(value)})
        ordering = params.get("ordering", "")
        if ordering and ordering.lstrip("-") in self.ordering_fields:
            # Khaali values (jaise kabhi login nahi kiya) hamesha aakhir me, Postgres aur SQLite dono par
            field = F(ordering.lstrip("-"))
            queryset = queryset.order_by(field.desc(nulls_last=True) if ordering.startswith("-") else field.asc(nulls_last=True), "-id")
        else:
            queryset = queryset.order_by(*self.default_ordering)
        return queryset

    # ---- audit ----
    def perform_create(self, serializer):
        instance = serializer.save()
        audit(self.request, "create", instance, str(instance))

    def perform_update(self, serializer):
        instance = serializer.save()
        audit(self.request, "update", instance, str(instance), {"fields": sorted(self.request.data.keys())})

    def perform_destroy(self, instance):
        audit(self.request, "delete", instance, str(instance))
        instance.delete()


# AdminViewSet pehle: taaki uske perform_create/update/destroy (audit log wale) mixins ke upar chalein
class AdminModelViewSet(
    AdminViewSet,
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
    mixins.ListModelMixin,
):
    pass


def audit(request, action: str, target=None, summary: str = "", data: dict | None = None) -> None:
    AdminAction.objects.create(
        admin=request.user if request.user.is_authenticated else None,
        action=action[:40],
        target_type=target._meta.model_name if hasattr(target, "_meta") else str(target or "")[:40],
        target_id=str(getattr(target, "pk", "") or "")[:40],
        summary=summary[:300],
        data=data or {},
    )
