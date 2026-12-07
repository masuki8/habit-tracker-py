from rest_framework import permissions


class IsOwner(permissions.BasePermission):
    """Allow access only to the object's owner."""

    def has_object_permission(self, request, view, obj):
        return obj.user_id == request.user.pk


class IsRecordTemplateOwner(permissions.BasePermission):
    """Allow access only to the owner of the associated habit."""

    def has_object_permission(self, request, view, obj):
        return obj.habit.user_id == request.user.pk
