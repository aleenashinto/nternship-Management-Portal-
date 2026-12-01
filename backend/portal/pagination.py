from rest_framework.pagination import PageNumberPagination


class OptionalPageNumberPagination(PageNumberPagination):
    """
    Phase 10 Pagination:
    Activates standard DRF pagination (`{count, next, previous, results}`) whenever the client
    passes `?page=` or `?page_size=`, while keeping unpaginated responses backwards-compatible
    for legacy callers that expect a flat list.
    """
    page_size = 25
    page_size_query_param = 'page_size'
    max_page_size = 200

    def paginate_queryset(self, queryset, request, view=None):
        if 'page' not in request.query_params and 'page_size' not in request.query_params:
            return None
        return super().paginate_queryset(queryset, request, view=view)
