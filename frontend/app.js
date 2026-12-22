const root = document.querySelector('#app')
const brand = '<a class="brand" href="#feed">TopTest</a>'
const esc = s => String(s??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
let me = JSON.parse(sessionStorage.getItem('user')||'null')
let revision = 0
const titles = {firstName:'Имя',lastName:'Фамилия',phone:'Телефон',username:'Логин',password:'Пароль',birthDay:'Дата рождения',image:'Фото',content:'Текст',title:'Заголовок',description:'Описание'}
function logout(){
  me=null
  sessionStorage.removeItem('user')
  location.hash='login'
}
async function request(path, method='GET', body){
  const login=path==='login'
  const headers=login?{'Content-Type':'application/json'}:me?{'X-Auth-Token':me.token}:{}
  let r
  try { r=await fetch('/api/'+path,{method,headers,body}) }
  catch { throw Error('Нет соединения. Проверьте запуск сайта и Docker.') }
  if(r.status===204)return
  const data=await r.json().catch(()=>({}))
  if(r.ok)return data
  if(r.status===403&&me&&data.error==='Необходимо авторизоваться'){logout();throw Error('Войдите снова.')}
  if(r.status===401){
    if(login)throw Error('Проверьте логин и пароль')
    logout()
    return Promise.reject(Error('Войдите снова.'))
  }
  if(Array.isArray(data.message)&&data.message.length){
    const issue=data.message[0]
    const message=String(issue.code)==='2'? (issue.path==='phone'?'Телефон уже зарегистрирован':'Имя пользователя уже занято'):issue.message
    throw Object.assign(Error(message),{field:issue.path})
  }
  if(Array.isArray(data.message))throw Error(data.message.map(x=>(titles[x.path]||x.path)+' — '+x.message).join('. '))
  throw Error(data.message || (r.status===404?'Публикация не найдена.':'Сервер недоступен. Проверьте backend в Docker.'))
}
function field(name,type='text',attrs='',value=''){
  return `<label>${titles[name]}<input name="${name}" type="${type}" required ${attrs} value="${esc(value)}"></label>`
}
const photo=label=>`<label>${label} · необязательно<input name="image" type="file" accept="image/jpeg,image/png"></label><small>JPG или PNG до 2 МБ, до 12 мегапикселей</small>`
const errorBox='<div class="error" role="alert"></div>'
function fieldError(form,key,text){
  const input=form.elements.namedItem(key)
  if(!input)return false
  const hint=document.createElement('div')
  hint.className='error field-error'
  hint.id='error-'+key
  hint.textContent=text
  input.setAttribute('aria-invalid','true')
  input.setAttribute('aria-describedby',hint.id)
  input.after(hint)
  return true
}
function validateFields(form,data){
  const reg=data.has('birthDay')
  let first
  for(const input of form.querySelectorAll('[required]')){
    const key=input.name
    const v=key==='password'?input.value:input.value.trim()
    let message=''
    if(!v)message=reg?'Это значение не должно быть пустым':'Поле не может быть пустым'
    else if(['firstName','lastName','username'].includes(key)&&(v.length<3||v.length>20))
      message=reg?'Значение не должно быть менее 3 и более 20 символов':'Неправильный логин. Может быть не менее 3 и не более 20 символов'
    else if(key==='username'&&!/^[A-Za-z0-9]+$/.test(v))message='Неправильный логин. Может состоять только из латинских букв и цифр, без спецсимволов'
    else if(key==='phone'&&!/^[+]\d{11}$/.test(v))message='Укажите верный номер телефона'
    else if(key==='birthDay'){
      const today=new Date()
      const [y,m,d]=v.split('-').map(Number)
      const age=today.getFullYear()-y-Number((today.getMonth()+1)*100+today.getDate()<m*100+d)
      if(!Number.isFinite(age)||age<18||age>100)message='Укажите верную дату рождения'
    }else if(reg&&key==='password'&&!/^(?=.*[a-z])(?=.*[A-Z])(?=.*[0-9])(?=.*[^a-zA-Z0-9\s]).{8,12}$/.test(v))
      message='Пароль от 8 до 12 символов, обязательно буква латиницы, цифра, спецсимвол, буквы в разном регистре'
    if(message){fieldError(form,key,message);first??=input}
  }
  first?.focus()
  return !first
}
function bind(action){
  const form=root.querySelector('form')
  form.noValidate=true
  form.onsubmit=async e=>{
    e.preventDefault()
    const btn=form.querySelector('button'), msg=form.querySelector('.error')
    if(btn.disabled)return
    btn.disabled=true
    msg.textContent=''
    form.querySelectorAll('.field-error').forEach(el=>el.remove())
    form.querySelectorAll('[aria-invalid]').forEach(el=>{el.removeAttribute('aria-invalid');el.removeAttribute('aria-describedby')})
    try{
      const data=new FormData(form), file=data.get('image')
      if(!validateFields(form,data))return
      if(!file?.name)data.delete('image')
      else if(file.size>2097152||!['image/png','image/jpeg'].includes(file.type))throw Error('Выберите JPG или PNG до 2 МБ.')
      await action(data)
     }catch(err){
      if(err.field&&fieldError(form,err.field,err.message))form.elements.namedItem(err.field).focus()
      else msg.textContent=err.message
    }
    finally{btn.disabled=false}
  }
}
function auth(reg){
  const person='minlength="3" maxlength="20"'
  root.innerHTML=`<div class="auth"><aside>${brand}<div><b class="tag">TOPTEST / ИСТОРИИ</b>
  <h2>${reg?'У каждой истории<br>есть начало.':'У каждого дня<br>есть история.'}</h2></div></aside>
  <section>${brand}<b class="tag">${reg?'РЕГИСТРАЦИЯ':'ВХОД'}</b><h1>${reg?'Создайте аккаунт':'С возвращением!'}</h1>
  <p>${reg?'Публикуйте свои истории и читайте других.':'Войдите, чтобы перейти к ленте.'}</p>
  <form>${reg?'<div class="row">'+field('firstName','text',person)+field('lastName','text',person)+'</div>':''}
  ${field('username','text',person+' pattern="[A-Za-z0-9]+" autocomplete="username" placeholder="Латиница и цифры"')}
  ${reg?'<div class="row">'+field('phone','tel','pattern="[+]\\d{11}" placeholder="+79991234567"')+field('birthDay','date')+'</div><small>Возраст от 18 до 100 лет</small>':''}
  ${field('password','password',reg?'minlength="8" maxlength="12" autocomplete="new-password"':'autocomplete="current-password"')}
  ${reg?'<small>8–12 знаков, заглавная и строчная латинские буквы, цифра и спецсимвол.</small>'+photo('Аватар'):''}
  ${errorBox}<button>${reg?'Создать аккаунт':'Войти'}</button></form>
  <p class="center">${reg?'Уже есть аккаунт? <a href="#login">Войти</a>':'Нет аккаунта? <a href="#register">Зарегистрироваться</a>'}</p></section></div>`
  bind(async data=>{
    const credentials=JSON.stringify({username:data.get('username').trim(),password:data.get('password')})
    if(reg){await request('registration','POST',data);location.hash='login';return}
    if(!root.querySelector('.auth'))return
    const account=await request('login','POST',credentials)
    if(!root.querySelector('.auth'))return
    me=account
    sessionStorage.setItem('user',JSON.stringify(me))
    location.hash='feed'
  })
}
const back='<a href="#feed">← К ленте</a>'
function cover(p){
  if(!p.mainImage?.cdnUrl)return ''
  const path=new URL(p.mainImage.cdnUrl,location.origin).pathname
  return /^\/media\/[a-f0-9]+$/.test(path)?`<img alt="" src="${path}">`:''
}
const meta=p=>`<small>${p.authorId===me.id?esc(me.username):'Автор №'+Number(p.authorId)} · ${new Date(p.createdAt).toLocaleDateString('ru-RU',{day:'numeric',month:'short',year:'numeric'})}</small>`
function editor(main,p={}){
  main.innerHTML=back+`<h1>${p.id?'Редактирование':'Новая публикация'}</h1><form>
  ${field('title','text','maxlength="40" placeholder="До 40 символов"',p.title)}
  ${field('description','text','maxlength="100" placeholder="Кратко о главном"',p.description)}
  <label>Текст публикации<textarea name="content" rows="8" maxlength="1000" required placeholder="До 1000 символов">${esc(p.content)}</textarea></label>
  ${photo(p.mainImage?'Заменить обложку':'Обложка')}${errorBox}
  <div class="actions"><a href="#${p.id?'post/'+p.id:'feed'}">Отмена</a><button>${p.id?'Сохранить':'Опубликовать'}</button></div></form>`
  bind(async data=>{
    const post=p.id?await request('posts/'+p.id,'PUT',data):(await request('createPost','POST',data)).item
    if(main.isConnected)location.hash='post/'+post.id
  })
}
async function render(){
  const rev=++revision
  window.scrollTo(0,0)
  const [page,id]=location.hash.slice(1).split('/')
  if(!me)return auth(page==='register')
  root.innerHTML=`<header>${brand}<a href="#feed">Лента</a><nav><span>${esc(me.username)}</span><button class="secondary">Выйти</button></nav></header><main>Загрузка…</main>`
  root.querySelector('button').onclick=logout
  const main=root.querySelector('main')
  try{
    if(page==='new'||(['post','edit'].includes(page)&&/^\d+$/.test(id))){
      main.className='narrow'
      if(page==='new')return editor(main)
      const p=await request('posts/'+id)
      if(rev!==revision)return
      const mine=p.authorId===me.id
      if(mine&&page==='edit')return editor(main,p)
      main.innerHTML=back+`<h1>${esc(p.title)}</h1>${meta(p)}${cover(p)}
        <article><strong>${esc(p.description)}</strong>\n\n${esc(p.content)}</article>
        ${mine?'<div class="actions"><a class="btn" href="#edit/'+id+'">Редактировать</a><button class="danger">Удалить</button></div>':''}${errorBox}`
      if(mine)main.querySelector('button').onclick=async()=>{
        if(!confirm('Удалить публикацию без возможности восстановления?'))return
        try{await request('posts/'+id,'DELETE');if(main.isConnected)location.hash='feed'}
        catch(err){main.querySelector('.error').textContent=err.message}
      }
    }else{
      const list=await request('posts')
      if(rev!==revision)return
      main.innerHTML=`<b class="tag">TOPTEST / БЛОГ</b><div class="actions"><h1>Лента публикаций</h1><a class="btn" href="#new">＋ Создать пост</a></div>
      ${list.length?'<div class="grid">'+list.map(p=>`<a class="card" href="#post/${Number(p.id)}">${cover(p)}<div>${meta(p)}<h2>${esc(p.title)}</h2><p>${esc(p.description)}</p></div></a>`).join('')+'</div>':'<p>Пока нет публикаций. Напишите первую историю.</p>'}`
    }
  }catch(err){main.innerHTML=back+errorBox+'<button>Повторить</button>';main.querySelector('.error').textContent=err.message;main.querySelector('button').onclick=render}
}
window.onhashchange=render
render()

