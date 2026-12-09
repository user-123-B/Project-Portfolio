FROM wordpress:latest

ENV STUDENT_NAME="張育嘉"
ENV STUDENT_ID="B2202803"

RUN sh -c 'printf "Name: %s\nID: %s\nCreated: %s\n" "$STUDENT_NAME" "$STUDENT_ID" "$(TZ=Asia/Taipei date "+%Y-%m-%d %H:%M:%S")" > /var/www/html/addinfo.txt'

RUN echo "AddDefaultCharset UTF-8" > /etc/apache2/conf-enabled/charset-utf8.conf