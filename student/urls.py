from django.urls import path
from student import views
from django.contrib.auth.views import LoginView

urlpatterns = [
path('studentclick', views.studentclick_view),
path('studentlogin', LoginView.as_view(template_name='student/studentlogin.html'),name='studentlogin'),
path('studentsignup', views.student_signup_view,name='studentsignup'),
path('student-dashboard', views.student_dashboard_view,name='student-dashboard'),
path('student-exam', views.student_exam_view,name='student-exam'),
path('take-exam/<int:pk>', views.take_exam_view,name='take-exam'),
path('start-exam/<int:pk>', views.start_exam_view,name='start-exam'),

path('calculate-marks', views.calculate_marks_view,name='calculate-marks'),
path('view-result', views.view_result_view,name='view-result'),
path('check-marks/<int:pk>', views.check_marks_view,name='check-marks'),
path('student-marks', views.student_marks_view,name='student-marks'),

path('view-exam-wrong-questions/<int:course_id>/<int:result_id>', views.view_exam_wrong_questions_view,name='view-exam-wrong-questions'),
path('add-to-error-book/<int:course_id>/<int:result_id>', views.add_to_error_book_view,name='add-to-error-book'),
path('error-book-dashboard', views.error_book_dashboard_view,name='error-book-dashboard'),

path('start-review-all', views.start_review_wrong_questions_view,name='start-review-all'),
path('start-review/<int:course_id>', views.start_review_wrong_questions_view,name='start-review'),
path('submit-review', views.submit_review_view,name='submit-review'),
]