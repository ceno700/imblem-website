from rest_framework.pagination import PageNumberPagination


def getPagination(queryset, request, serializerClass, many=True):
    page_size = request.query_params.get('page_size')
    paginator = PageNumberPagination()
    if page_size is not None and int(page_size) > 0:
        paginator.page_size = page_size
    else:
        paginator.page_size = 50
    result_page = paginator.paginate_queryset(queryset, request)
    if serializerClass is not None:
        serializer = serializerClass(result_page, many=many, context={"request": request})
        return paginator.get_paginated_response(serializer.data)
    else:
        return paginator.get_paginated_response(result_page)
