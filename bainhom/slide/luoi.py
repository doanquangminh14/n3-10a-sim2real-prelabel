from PIL import Image
for g,ix in (('a',(1,2,3,4)),('b',(5,6,7,8)),('c',(9,10))):
  m=Image.new('RGB',(2010,((len(ix)+1)//2)*568),'white')
  for i,k in enumerate(ix): m.paste(Image.open(f'kq_png/Slide{k}.PNG').convert('RGB').resize((1000,562)),((i%2)*1008,(i//2)*568))
  m.save(f'kq_{g}.jpg')
