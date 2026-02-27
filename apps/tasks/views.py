from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from django.utils import timezone
from .models import Project, Task, TaskComment
from .forms import ProjectForm, TaskForm, TaskCommentForm


@login_required
def dashboard(request):
    user = request.user
    my_tasks = Task.objects.filter(
        Q(assigned_to=user) | Q(created_by=user)
    ).distinct().order_by('status', 'priority')

    todo = my_tasks.filter(status='todo')
    in_progress = my_tasks.filter(status='in_progress')
    in_review = my_tasks.filter(status='review')
    done = my_tasks.filter(status='done')[:5]
    overdue = [t for t in my_tasks if t.is_overdue]

    projects = Project.objects.filter(
        Q(owner=user) | Q(members=user)
    ).distinct()

    context = {
        'todo': todo,
        'in_progress': in_progress,
        'in_review': in_review,
        'done': done,
        'overdue': overdue,
        'projects': projects,
        'total_tasks': my_tasks.count(),
        'completed_tasks': my_tasks.filter(status='done').count(),
    }
    return render(request, 'tasks/dashboard.html', context)


@login_required
def project_list(request):
    user = request.user
    projects = Project.objects.filter(
        Q(owner=user) | Q(members=user)
    ).distinct()
    return render(request, 'tasks/project_list.html', {'projects': projects})


@login_required
def project_detail(request, pk):
    project = get_object_or_404(Project, pk=pk)
    tasks = project.tasks.all()

    status_filter = request.GET.get('status', '')
    priority_filter = request.GET.get('priority', '')
    if status_filter:
        tasks = tasks.filter(status=status_filter)
    if priority_filter:
        tasks = tasks.filter(priority=priority_filter)

    grouped = {
        'todo': tasks.filter(status='todo'),
        'in_progress': tasks.filter(status='in_progress'),
        'review': tasks.filter(status='review'),
        'done': tasks.filter(status='done'),
    }
    context = {
        'project': project,
        'tasks': tasks,
        'grouped': grouped,
        'status_filter': status_filter,
        'priority_filter': priority_filter,
    }
    return render(request, 'tasks/project_detail.html', context)


@login_required
def project_create(request):
    if request.method == 'POST':
        form = ProjectForm(request.POST)
        if form.is_valid():
            project = form.save(commit=False)
            project.owner = request.user
            project.save()
            form.save_m2m()
            messages.success(request, 'Project created!')
            return redirect(project.get_absolute_url())
    else:
        form = ProjectForm()
    return render(request, 'tasks/project_form.html', {'form': form, 'action': 'Create'})


@login_required
def project_edit(request, pk):
    project = get_object_or_404(Project, pk=pk, owner=request.user)
    if request.method == 'POST':
        form = ProjectForm(request.POST, instance=project)
        if form.is_valid():
            form.save()
            messages.success(request, 'Project updated!')
            return redirect(project.get_absolute_url())
    else:
        form = ProjectForm(instance=project)
    return render(request, 'tasks/project_form.html', {'form': form, 'action': 'Edit', 'project': project})


@login_required
def project_delete(request, pk):
    project = get_object_or_404(Project, pk=pk, owner=request.user)
    if request.method == 'POST':
        project.delete()
        messages.success(request, 'Project deleted.')
        return redirect('tasks:project_list')
    return render(request, 'tasks/project_confirm_delete.html', {'project': project})


@login_required
def task_list(request):
    user = request.user
    tasks = Task.objects.filter(
        Q(assigned_to=user) | Q(created_by=user)
    ).distinct()

    status_filter = request.GET.get('status', '')
    priority_filter = request.GET.get('priority', '')
    query = request.GET.get('q', '')

    if status_filter:
        tasks = tasks.filter(status=status_filter)
    if priority_filter:
        tasks = tasks.filter(priority=priority_filter)
    if query:
        tasks = tasks.filter(Q(title__icontains=query) | Q(description__icontains=query))

    context = {
        'tasks': tasks,
        'status_filter': status_filter,
        'priority_filter': priority_filter,
        'query': query,
    }
    return render(request, 'tasks/task_list.html', context)


@login_required
def task_detail(request, pk):
    task = get_object_or_404(Task, pk=pk)
    comments = task.comments.all()
    comment_form = TaskCommentForm()

    if request.method == 'POST':
        comment_form = TaskCommentForm(request.POST)
        if comment_form.is_valid():
            comment = comment_form.save(commit=False)
            comment.task = task
            comment.author = request.user
            comment.save()
            messages.success(request, 'Comment added!')
            return redirect(task.get_absolute_url())

    context = {
        'task': task,
        'comments': comments,
        'comment_form': comment_form,
    }
    return render(request, 'tasks/task_detail.html', context)


@login_required
def task_create(request, project_pk=None):
    project = None
    if project_pk:
        project = get_object_or_404(Project, pk=project_pk)

    if request.method == 'POST':
        form = TaskForm(request.POST, user=request.user)
        if form.is_valid():
            task = form.save(commit=False)
            task.created_by = request.user
            if project:
                task.project = project
            task.save()
            messages.success(request, 'Task created!')
            return redirect(task.get_absolute_url())
    else:
        initial = {}
        if project:
            initial['project'] = project
        form = TaskForm(user=request.user, initial=initial)

    return render(request, 'tasks/task_form.html', {'form': form, 'action': 'Create', 'project': project})


@login_required
def task_edit(request, pk):
    task = get_object_or_404(Task, pk=pk)
    if request.method == 'POST':
        form = TaskForm(request.POST, instance=task, user=request.user)
        if form.is_valid():
            task = form.save(commit=False)
            if task.status == 'done' and not task.completed_at:
                task.completed_at = timezone.now()
            task.save()
            messages.success(request, 'Task updated!')
            return redirect(task.get_absolute_url())
    else:
        form = TaskForm(instance=task, user=request.user)
    return render(request, 'tasks/task_form.html', {'form': form, 'action': 'Edit', 'task': task})


@login_required
def task_delete(request, pk):
    task = get_object_or_404(Task, pk=pk)
    if request.method == 'POST':
        project = task.project
        task.delete()
        messages.success(request, 'Task deleted.')
        if project:
            return redirect(project.get_absolute_url())
        return redirect('tasks:task_list')
    return render(request, 'tasks/task_confirm_delete.html', {'task': task})


@login_required
def task_update_status(request, pk):
    task = get_object_or_404(Task, pk=pk)
    if request.method == 'POST':
        new_status = request.POST.get('status')
        if new_status in dict(Task.STATUS_CHOICES):
            task.status = new_status
            if new_status == 'done':
                task.completed_at = timezone.now()
            task.save()
            messages.success(request, f'Task marked as {task.get_status_display()}.')
    return redirect(request.META.get('HTTP_REFERER', task.get_absolute_url()))