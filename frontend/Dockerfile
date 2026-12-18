FROM node:24-alpine

WORKDIR /nextjs

COPY . .

RUN npm install -g pnpm

COPY package.json pnpm-lock.yaml ./

RUN pnpm install

CMD ["pnpm", "dev", "--hostname", "0.0.0.0"]
