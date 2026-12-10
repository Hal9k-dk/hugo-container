FROM alpine:3.22

RUN apk add --no-cache nginx nginx-mod-http-js \
    && mkdir -p /run/nginx /data/site/current

COPY www/ /data/site/current/

CMD ["nginx", "-g", "daemon off;"]
