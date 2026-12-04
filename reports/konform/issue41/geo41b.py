import cv2,numpy as np,glob,os
BG='/opt/data/local/comi-hd-repo/comi-hd-final/hd/backgrounds/bg_0014.png'
def feat(im,s=0.25):
    g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY); g=cv2.resize(g,None,fx=s,fy=s,interpolation=cv2.INTER_AREA)
    orb=cv2.ORB_create(nfeatures=6000,fastThreshold=10); return orb.detectAndCompute(g,None),s
b=cv2.imread(BG); (k2,d2),s2=feat(b)
for name in ['shot1.png','shot2.png']:
    a=cv2.imread('/opt/data/worktrees/comi-c/reports/konform/issue41/'+name)
    (k1,d1),s1=feat(a)
    bf=cv2.BFMatcher(cv2.NORM_HAMMING)
    m=bf.knnMatch(d1,d2,k=2); good=[x for x,y in m if x.distance<0.75*y.distance]
    src=np.float32([k1[x.queryIdx].pt for x in good]).reshape(-1,1,2)
    dst=np.float32([k2[x.trainIdx].pt for x in good]).reshape(-1,1,2)
    H,mask=cv2.findHomography(src,dst,cv2.RANSAC,4.0); inl=int(mask.sum())
    h,w=a.shape[:2]
    # H input is shot*0.25, output bg*0.25 == bg_game (since bg is 4x game and 0.25*4=1)
    corners=(np.float32([[0,0],[w,0],[0,h],[w,h]]).reshape(-1,1,2))*s1
    game=cv2.perspectiveTransform(corners,H).reshape(-1,2)
    print(name,'inliers',inl,'scale',round(float(np.sqrt(abs(np.linalg.det(H[:2,:2])))),3))
    print('  game TL,TR,BL,BR:',np.round(game,1).tolist())
    print('  crop game px:',round(float(np.linalg.norm(game[1]-game[0])),1),'x',round(float(np.linalg.norm(game[2]-game[0])),1))
