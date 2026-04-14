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
                    'question': questions[i],
                    'student_answer': selected_ans,
                    'question_index': i + 1
                })
        student = models.Student.objects.get(user_id=request.user.id)
        result = QMODEL.Result()
        result.marks=total_marks
        result.exam=course
        result.student=student
        result.save()
        
        request.session['wrong_questions'] = [
            {
                'question_id': wq['question'].id,
                'student_answer': wq['student_answer'],
                'question_index': wq['question_index']
            } for wq in wrong_questions
        ]
        request.session['exam_course_id'] = course_id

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
    return render(request,'student/check_marks.html',{'results':results})

@login_required(login_url='studentlogin')
@user_passes_test(is_student)
def student_marks_view(request):
    courses=QMODEL.Course.objects.all()
    return render(request,'student/student_marks.html',{'courses':courses})

@login_required(login_url='studentlogin')
@user_passes_test(is_student)
def view_exam_wrong_questions(request):
    wrong_questions_data = request.session.get('wrong_questions', [])
    course_id = request.session.get('exam_course_id')
    
    wrong_questions = []
    course = None
    if course_id:
        course = QMODEL.Course.objects.get(id=course_id)
        for wq_data in wrong_questions_data:
            question = QMODEL.Question.objects.get(id=wq_data['question_id'])
            wrong_questions.append({
                'question': question,
                'student_answer': wq_data['student_answer'],
                'question_index': wq_data['question_index']
            })
    
    return render(request, 'student/view_exam_wrong_questions.html', {
        'wrong_questions': wrong_questions,
        'course': course
    })

@login_required(login_url='studentlogin')
@user_passes_test(is_student)
def add_to_wrongbook(request):
    wrong_questions_data = request.session.get('wrong_questions', [])
    course_id = request.session.get('exam_course_id')
    
    if wrong_questions_data and course_id:
        student = models.Student.objects.get(user_id=request.user.id)
        course = QMODEL.Course.objects.get(id=course_id)
        
        for wq_data in wrong_questions_data:
            question = QMODEL.Question.objects.get(id=wq_data['question_id'])
            existing = QMODEL.WrongQuestion.objects.filter(
                student=student, 
                question=question
            ).exists()
            if not existing:
                wrong_question = QMODEL.WrongQuestion(
                    student=student,
                    question=question,
                    course=course,
                    student_answer=wq_data['student_answer'] or '未作答'
                )
                wrong_question.save()
        
        if 'wrong_questions' in request.session:
            del request.session['wrong_questions']
        if 'exam_course_id' in request.session:
            del request.session['exam_course_id']
    
    return HttpResponseRedirect('/student/wrongbook')

@login_required(login_url='studentlogin')
@user_passes_test(is_student)
def wrongbook_view(request):
    student = models.Student.objects.get(user_id=request.user.id)
    all_wrong_questions = QMODEL.WrongQuestion.objects.filter(student=student)
    
    total_count = all_wrong_questions.count()
    
    course_stats = {}
    for wq in all_wrong_questions:
        course_name = wq.course.course_name
        if course_name not in course_stats:
            course_stats[course_name] = 0
        course_stats[course_name] += 1
    
    recent_wrong_questions = all_wrong_questions[:10]
    
    return render(request, 'student/wrongbook.html', {
        'total_count': total_count,
        'course_stats': course_stats,
        'recent_wrong_questions': recent_wrong_questions
    })
  