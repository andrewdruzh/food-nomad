from uuid import uuid4


def rename_file(filename, request):

    file_extension = filename.split('.')[-1]

    # set filename as random string
    return f'{uuid4().hex}.{file_extension}'
