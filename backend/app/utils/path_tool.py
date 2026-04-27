import  os

def get_project_root() -> str:

    """
    获取工程所在的根目录 【当前文件】
    :return:
    """
    current_file = os.path.abspath(__file__)

    current_dir =  os.path.dirname(current_file)  # 当前文件所在目录
    project_root_path = os.path.dirname(current_dir)  # 工程根目录
    return project_root_path


def get_abs_path(relative_path:str) -> str:
    """
    获取一个相对路径的绝对路径
    :param relative_path: 相对路径
    :return: 绝对路径
    """
    project_root_path = get_project_root()
    abs_path = os.path.join(project_root_path, relative_path)
    if '.env' or 'static' or 'log' in relative_path:
        abs_path = abs_path.replace('app', '')
    return abs_path