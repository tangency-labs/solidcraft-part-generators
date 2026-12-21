"""Views of the inserted guideway."""
def views(part):
    return [('', {'target':[0,0,0], 'yaw':-.7,'pitch':.5,'distance':max(150,part.length*1.5)})]
