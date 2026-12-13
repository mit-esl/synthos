"""Scoped editorial access. Public delivery and operations admin are separate."""

from django.core.exceptions import PermissionDenied
from django.db.models import Exists, Q

from .models import (
    Affiliation,
    ContentRecord,
    EditorialGrant,
    MediaAsset,
    Person,
    ProfileLink,
    Project,
    ProjectEditingAssignment,
    Publication,
    ResearchArea,
    Site,
    SitePlacement,
)

Scope = EditorialGrant.Scope

# Scalar writes only. Relationships, media, ownership and placement are not
# mass-assignable; new model fields must be explicitly opted in here.
_PROFILE = {"bio", "public_email", "website_url"}
_ASSIGNED = {"summary", "body", "website_url"}
_FIELDS = {
    Person: _PROFILE | {"display_name", "title"},
    Project: _ASSIGNED
    | {"title", "status", "start_year", "end_year", "started_on", "ended_on"},
    ResearchArea: {"title", "summary", "body", "position"},
    Publication: {
        "title",
        "kind",
        "year",
        "published_on",
        "venue",
        "citation_details",
        "abstract",
        "doi",
        "publisher_url",
        "repository_url",
    },
}
_RELATIONS = {
    (Project, "areas"): ResearchArea,
    (Project, "people"): Person,
    (Publication, "areas"): ResearchArea,
    (Publication, "authors"): Person,
    (Publication, "projects"): Project,
}


def _require_all(queryset, ids):
    """Never silently skip missing or unauthorized members of a batch."""
    requested = set(ids)
    if not requested:
        raise PermissionDenied
    if queryset.filter(pk__in=requested).count() != len(requested):
        raise PermissionDenied


def _owned(grants):
    return Q(
        owning_group_id__in=grants.filter(scope=Scope.GROUP).values("group_id")
    ) | (
        Q(owning_group__isnull=True)
        & Exists(grants.filter(scope=Scope.UMBRELLA))
    )


def _direct(grants):
    return _owned(grants) | Q(
        pk__in=grants.filter(scope=Scope.RECORD).values("record_id")
    )


class EditorialAccess:
    """Build fresh querysets for one authenticated Django principal.

    Querysets limit rows, not serialized fields. Use the require methods for
    writes, inside the caller's transaction, with validated IDs and field names.
    Staff and superuser flags are not editorial grants.
    """

    def __init__(self, user):
        self.user_id = (
            user.pk if user.is_authenticated and user.is_active else None
        )

    @property
    def grants(self):
        # Recheck active status in SQL even if the session user is stale.
        return EditorialGrant.objects.filter(
            user_id=self.user_id, user__is_active=True
        )

    def _personal(self, model, fields):
        # A relationship only narrows edit access. It never confers the other
        # permissions in a role, even if that role is reused at group scope.
        grants = self.grants.filter(role__edit=True)
        allowed = Q(pk__in=[])
        if model in (ContentRecord, Person) and fields <= _PROFILE:
            profiles = ProfileLink.objects.filter(user_id=self.user_id)
            allowed |= Q(pk__in=profiles.values("person_id")) & Exists(
                grants.filter(scope=Scope.OWN_PROFILE)
            )
        if model in (ContentRecord, Project) and fields <= _ASSIGNED:
            assigned = ProjectEditingAssignment.objects.filter(
                user_id=self.user_id, revoked_at__isnull=True
            )
            allowed |= Q(pk__in=assigned.values("project_id")) & Exists(
                grants.filter(scope=Scope.ASSIGNED_PROJECTS)
            )
        return allowed

    def _editable(self, model, fields):
        return _direct(self.grants.filter(role__edit=True)) | self._personal(
            model, fields
        )

    def records(self, model=ContentRecord, *, action="view"):
        """Start lists, searches, autocomplete and direct-ID reads here."""
        if model is not ContentRecord and model not in _FIELDS:
            raise PermissionDenied
        grants = self.grants
        match action:
            case "view":
                permitted = _direct(
                    grants.filter(Q(role__edit=True) | Q(role__publish=True))
                ) | self._personal(model, set())
            case "edit":
                permitted = self._editable(model, set())
            case "publish":
                permitted = _direct(grants.filter(role__publish=True))
            case "withdraw":
                permitted = _direct(grants.filter(role__withdraw=True))
            case "import":
                permitted = _owned(grants.filter(role__edit=True)) & _owned(
                    grants.filter(role__import_records=True)
                )
            case _:
                raise PermissionDenied
        return model.objects.filter(permitted)

    def require_edit(self, model, ids, fields, *, importing=False):
        """Authorize the whole change, including every field on every row."""
        fields = set(fields)
        if not fields or not fields <= _FIELDS.get(model, set()):
            raise PermissionDenied
        if importing:
            rows = self.records(model, action="import")
        else:
            rows = model.objects.filter(self._editable(model, fields))
        _require_all(rows, ids)

    def require_create(self, model, owner_id, fields, *, importing=False):
        """The caller supplies the intended owner separately; None is shared."""
        fields = set(fields)
        if (
            model not in _FIELDS
            or not fields
            or not fields <= _FIELDS[model] | {"slug"}
        ):
            raise PermissionDenied
        if owner_id is None:
            if model is ResearchArea:
                raise PermissionDenied
            grants = self.grants.filter(scope=Scope.UMBRELLA)
        else:
            grants = self.grants.filter(scope=Scope.GROUP, group_id=owner_id)
        if not grants.filter(role__edit=True).exists():
            raise PermissionDenied
        if importing and not grants.filter(role__import_records=True).exists():
            raise PermissionDenied

    def require_links(self, model, record_id, relation, related_ids):
        """Check both sides of a link, not authority to edit the related body."""
        target = _RELATIONS.get((model, relation))
        if target is None:
            raise PermissionDenied
        # Personal grants cannot rewrite the relationship graph.
        parents = model.objects.filter(
            _direct(self.grants.filter(role__edit=True))
        )
        _require_all(parents, [record_id])
        _require_all(self.records(target), related_ids)

    def affiliations(self):
        """Maintain a group's own affiliations without access to profile bodies."""
        grants = self.grants.filter(
            scope=Scope.GROUP, role__edit_affiliations=True
        )
        return Affiliation.objects.filter(
            group_id__in=grants.values("group_id")
        )

    def require_affiliation_edit(self, person_id, affiliation_id, fields):
        allowed = {"category", "title", "position", "starts_on", "ends_on"}
        fields = set(fields)
        if not fields or not fields <= allowed:
            raise PermissionDenied
        _require_all(
            self.affiliations().filter(person_id=person_id), [affiliation_id]
        )

    def files(self):
        """Editorial downloads only, via a current in-scope attachment."""
        records = self.records()
        return MediaAsset.objects.filter(
            Q(publications__pk__in=records)
            | Q(image_uses__record_id__in=records),
            visibility__in=[
                MediaAsset.Visibility.PRIVATE,
                MediaAsset.Visibility.APPROVED,
            ],
        ).distinct()

    def curatable_placements(self):
        sites = self.grants.filter(scope=Scope.SITE, role__curate=True)
        return (
            SitePlacement.objects.all()
            .published()
            .filter(site_id__in=sites.values("site_id"))
        )

    def require_publish(self, record_id, site_ids):
        """Authorize only the listed destinations; omission never withdraws."""
        _require_all(self.records(action="publish"), [record_id])
        existing = (
            SitePlacement.objects.all().published().filter(record_id=record_id)
        )
        additions = self.grants.filter(scope=Scope.SITE, role__place=True)
        sites = Site.objects.filter(
            Q(pk__in=existing.values("site_id"))
            | Q(pk__in=additions.values("site_id"))
        )
        _require_all(sites, site_ids)
