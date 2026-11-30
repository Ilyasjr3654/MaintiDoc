import os
import requests
import streamlit as st

st.set_page_config(page_title='MaintiDoc - recherche L2', layout='wide')
st.title('MaintiDoc - recherche documentaire')
st.caption('Documents de simulation. Les resultats montrent les sources retrouvees.')
token = st.sidebar.text_input('Jeton personnel', type='password')
st.sidebar.caption('Le serveur determine les groupes a partir du jeton.')
mode = st.sidebar.radio('Recherche', ['multimodal', 'text'])
question = st.text_input('Votre question')
photo = st.file_uploader('Photo facultative', type=['png', 'jpg', 'jpeg'])
if st.button('Rechercher') and question:
    headers = {'Authorization': f'Bearer {token}'}
    base = os.getenv('API_URL', 'http://localhost:8000')
    response = requests.post(base + '/search', data={'question': question, 'mode': mode},
                             files={'photo': (photo.name, photo.getvalue(), photo.type)} if photo else None,
                             headers=headers, timeout=180)
    if response.status_code != 200:
        st.error(f'Requete refusee ({response.status_code})')
    else:
        results = response.json()['results']
        if not results:
            st.info('Aucun resultat dans les documents autorises.')
        for rank, item in enumerate(results, 1):
            st.subheader(f"{rank}. {item['titre']} - p.{item['page']}")
            st.caption(f"{item['document_id']} | {item['type_element']} | score RRF {item['score']:.5f}")
            st.write(item.get('text', '')[:700])
            image = requests.get(f"{base}/elements/{item['element_id']}/image", headers=headers, timeout=30)
            if image.status_code == 200:
                st.image(image.content, width=380)
            else:
                st.warning('Ouverture de la page refusee')

st.divider()
st.subheader('Consulter une source')
element = st.text_input('Identifiant de la page ou figure')
if st.button('Ouvrir la source') and element:
    base = os.getenv('API_URL', 'http://localhost:8000')
    response = requests.get(f'{base}/elements/{element}/image',
                            headers={'Authorization': f'Bearer {token}'}, timeout=60)
    if response.status_code == 403:
        st.error('Acces refuse (HTTP 403) : ce document appartient a un autre groupe.')
    elif response.status_code == 200:
        st.image(response.content,width=500)
    else:
        st.error(f'Ouverture refusee ({response.status_code})')
