from django.shortcuts import render,redirect,reverse
from . import forms,models
from django.db.models import Sum
from django.contrib.auth.models import Group
from django.http import HttpResponseRedirect
from django.contrib.auth.decorators import login_required,user_passes_test
from django.conf import settings
from datetime import date, timedelta
from quiz import models as QMODEL
from teacher import models as TMODEL


#for showing signup/login button for student
def studentclick_view(request):
    if request.user.is_authenticated:
        return HttpResponseRedirect('afterlogin')
    return render(request,'student/studentclick.html')

def student_signup_view(request):
    userForm=forms.StudentUserForm()
    studentForm=forms.StudentForm()
    mydict={'userForm':userForm,'studentForm':studentForm}
    if request.method=='POST':
        userForm=forms.StudentUserForm(request.POST)
        studentForm=forms.StudentForm(request.POST,request.FILES)
        if userForm.is_valid() and studentForm.is_valid():
            user=userForm.save()
            user.set_password(user.password)
            user.save()
            student=studentForm.save(commit=False)
            student.user=user
            student.save()
            my_student_group = Group.objects.get_or_create(name='STUDENT')
            my_student_group[0].user_set.add(user)
        return HttpResponseRedirect('studentlogin')
    return render(request,'student/studentsignup.html',context=mydict)

def is_student(user):
    return user.groups.filter(name='STUDENT').exists()

@login_required(login_url='studentlogin')
@user_passes_test(is_student)
def student_dashboard_view(request):
    dict={
    
    'total_course':QMODEL.Course.objects.all().count(),
    'total_question':QMODEL.Question.objects.all().count(),
    }
    return render(request,'student/student_dashboard.html',context=dict)

@login_required(login_url='studentlogin')
@user_passes_test(is_student)
def student_exam_view(request):
    courses=QMODEL.Course.objects.all()
    return render(request,'student/student_exam.html',{'courses':courses})

@login_required(login_url='studentlogin')
@user_passes_test(is_student)
def take_exam_view(request,pk):
    course=QMODEL.Course.objects.get(id=pk)
    total_questions=QMODEL.Question.objects.all().filter(course=course).count()
    questions=QMODEL.Question.objects.all().filter(course=course)
    total_marks=0
    for q in questions:
        total_marks=total_marks + q.marks
    
    return render(request,'student/take_exam.html',{'course':course,'total_questions':total_questions,'total_marks':total_marks})

@login_required(login_url='studentlogin')
@user_passes_test(is_student)
def start_exam_view(request,pk):
    course=QMODEL.Course.objects.get(id=pk)
    questions=QMODEL.Question.objects.all().filter(course=course)
    if request.method=='POST':
        pass
    response= render(request,'student/start_exam.html',{'course':course,'questions':questions})
    response.set_cookie('course_id',course.id)
    return response


@login_required(login_url='studentlogin')
@user_passes_test(is_student)
def calculate_marks_view(request):
    if request.COOKIES.get('course_id') is not None:
        course_id = request.COOKIES.get('course_id')
        course=QMODEL.Course.objects.get(id=course_id)
        
        total_marks=0
        questions=QMODEL.Question.objects.all().filter(course=course)
        wrong_questions = []
        for i in range(len(questions)):
            
            selected_ans = request.COOKIES.get(str(i+1))
            actual_answer = questions[i].answer
            if selected_ans == actual_answer:
                total_marks = total_marks + questions[i].marks
            else:
                wrong_questions.append({
                    'question_id': questions[i].id,
                    'selected_answer': selected_ans
                })
        student = models.Student.objects.get(user_id=request.user.id)
        result = QMODEL.Result()
        result.marks=total_marks
        result.exam=course
        result.student=student
        result.save()
        
        request.session['latest_exam_wrong_questions'] = {
            'course_id': course.id,
            'result_id': result.id,
            'wrong_questions': wrong_questions
        }

        return HttpResponseRedirect('view-result')



@login_required(login_url='studentlogin')
@user_passes_test(is_student)
def view_result_view(request):
    courses=QMODEL.Course.objects.all()
    return render(request,'student/view_result.html',{'courses':courses})
    

@login_required(login_url='studentlogin')
@user_passes_test(is_student)
def check_marks_view(request,pk):
    course=QMODEL.Course.objects.get(id=pk)
    student = models.Student.objects.get(user_id=request.user.id)
    results= QMODEL.Result.objects.all().filter(exam=course).filter(student=student)
    
    latest_exam_data = request.session.get('latest_exam_wrong_questions')
    show_wrong_button = False
    result_id = None
    if latest_exam_data and latest_exam_data['course_id'] == pk:
        show_wrong_button = True
        result_id = latest_exam_data['result_id']
    
    return render(request,'student/check_marks.html',{
        'results':results,
        'show_wrong_button':show_wrong_button,
        'course_id':pk,
        'result_id':result_id
    })

@login_required(login_url='studentlogin')
@user_passes_test(is_student)
def student_marks_view(request):
    courses=QMODEL.Course.objects.all()
    return render(request,'student/student_marks.html',{'courses':courses})

@login_required(login_url='studentlogin')
@user_passes_test(is_student)
def view_exam_wrong_questions_view(request, course_id, result_id):
    course = QMODEL.Course.objects.get(id=course_id)
    student = models.Student.objects.get(user_id=request.user.id)
    
    latest_exam_data = request.session.get('latest_exam_wrong_questions')
    wrong_questions_data = []
    
    if latest_exam_data and latest_exam_data['course_id'] == course_id:
        for item in latest_exam_data['wrong_questions']:
            question = QMODEL.Question.objects.get(id=item['question_id'])
            wrong_questions_data.append({
                'question': question,
                'selected_answer': item['selected_answer']
            })
    
    return render(request, 'student/view_wrong_questions.html', {
        'course': course,
        'result_id': result_id,
        'wrong_questions': wrong_questions_data
    })

@login_required(login_url='studentlogin')
@user_passes_test(is_student)
def add_to_error_book_view(request, course_id, result_id):
    student = models.Student.objects.get(user_id=request.user.id)
    course = QMODEL.Course.objects.get(id=course_id)
    
    latest_exam_data = request.session.get('latest_exam_wrong_questions')
    if latest_exam_data and latest_exam_data['course_id'] == course_id:
        for item in latest_exam_data['wrong_questions']:
            question = QMODEL.Question.objects.get(id=item['question_id'])
            QMODEL.WrongQuestion.objects.get_or_create(
                student=student,
                question=question,
                defaults={
                    'exam': course,
                    'selected_answer': item['selected_answer']
                }
            )
    
    return HttpResponseRedirect(reverse('check-marks', args=[course_id]))

@login_required(login_url='studentlogin')
@user_passes_test(is_student)
def error_book_dashboard_view(request):
    from django.db.models import Count
    student = models.Student.objects.get(user_id=request.user.id)
    
    total_wrong = QMODEL.WrongQuestion.objects.filter(student=student).count()
    
    wrong_by_course = QMODEL.WrongQuestion.objects.filter(student=student)\
        .values('exam__id', 'exam__course_name')\
        .annotate(count=Count('id'))\
        .order_by('-count')
    
    recent_wrong = QMODEL.WrongQuestion.objects.filter(student=student)\
        .select_related('question', 'exam')\
        .order_by('-added_date')[:10]
    
    return render(request, 'student/error_book_dashboard.html', {
        'total_wrong': total_wrong,
        'wrong_by_course': wrong_by_course,
        'recent_wrong': recent_wrong
    })

@login_required(login_url='studentlogin')
@user_passes_test(is_student)
def start_review_wrong_questions_view(request, course_id=0):
    student = models.Student.objects.get(user_id=request.user.id)
    
    if course_id and course_id > 0:
        wrong_questions = QMODEL.WrongQuestion.objects.filter(student=student, exam_id=course_id)\
            .select_related('question')
        course = QMODEL.Course.objects.get(id=course_id)
        title = f"{course.course_name} - 错题重做"
    else:
        wrong_questions = QMODEL.WrongQuestion.objects.filter(student=student)\
            .select_related('question')
        title = "全部错题重做"
    
    return render(request, 'student/review_wrong_questions.html', {
        'title': title,
        'course_id': course_id,
        'wrong_questions': wrong_questions
    })

@login_required(login_url='studentlogin')
@user_passes_test(is_student)
def submit_review_view(request):
    if request.method == 'POST':
        student = models.Student.objects.get(user_id=request.user.id)
        course_id = int(request.POST.get('course_id', 0))
        
        review_results = []
        correct_count = 0
        
        wrong_questions = QMODEL.WrongQuestion.objects.filter(student=student)\
            .select_related('question')
        
        for wq in wrong_questions:
            selected_ans = request.POST.get(f'question_{wq.question.id}')
            is_correct = selected_ans == wq.question.answer
            
            if is_correct:
                correct_count += 1
            
            review_results.append({
                'question': wq.question,
                'selected_answer': selected_ans,
                'is_correct': is_correct
            })
        
        total_count = len(review_results)
        
        return render(request, 'student/review_result.html', {
            'correct_count': correct_count,
            'total_count': total_count,
            'review_results': review_results,
            'course_id': course_id
        })
    return HttpResponseRedirect('error-book-dashboard')