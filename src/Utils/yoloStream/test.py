import cv2
# 打开默认摄像头（0表示第一个摄像头）
cap = cv2.VideoCapture(0)
if not cap.isOpened():
   print("无法打开摄像头")
   exit()
while True:
   # 逐帧读取
   ret, frame = cap.read()
   if not ret:
       print("无法接收帧")
       break
   # 可选：左右翻转画面
   #frame = cv2.flip(frame, 1)
   # 显示画面
   cv2.imshow('Camera', frame)
   # 按 q 键退出
   if cv2.waitKey(1) & 0xFF == ord('q'):
       break
# 释放资源
cap.release()
cv2.destroyAllWindows()